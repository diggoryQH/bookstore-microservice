"""
Saga Orchestrator for Order Creation.

Implements the Saga pattern with the following steps:
1. Create Order (pending)
2. Reserve Payment → payment_reserved
3. Reserve Shipping → shipping_reserved
4. Confirm Order → confirmed

If any step fails, compensating transactions are executed in reverse order.
"""
import logging, requests, uuid
from .models import Order, OrderItem, SagaLog
from .event_bus import publish_event

logger = logging.getLogger(__name__)

PAY_SERVICE_URL = "http://pay-service:8000"
SHIP_SERVICE_URL = "http://ship-service:8000"
CART_SERVICE_URL = "http://cart-service:8000"

# Global flag for fault simulation
_simulate_shipping_failure = False


def set_fault_simulation(enabled):
    global _simulate_shipping_failure
    _simulate_shipping_failure = enabled


def get_fault_simulation():
    return _simulate_shipping_failure


class OrderSaga:
    def __init__(self, order):
        self.order = order
        self.payment_id = None
        self.shipment_id = None

    def _log_step(self, step, status, detail=''):
        SagaLog.objects.create(
            order=self.order,
            step=step,
            status=status,
            detail=detail
        )

    def execute(self):
        """Execute the full saga. Returns (success, order, message)."""
        try:
            # Step 1: Order already created with status=pending
            self._log_step('create_order', 'success', f'Order {self.order.id} created')
            publish_event('order.created', {
                'order_id': self.order.id,
                'customer_id': self.order.customer_id,
                'total_amount': str(self.order.total_amount),
            })

            # Step 2: Reserve Payment
            if not self._reserve_payment():
                self._compensate_from('payment')
                return False, self.order, 'Payment reservation failed'

            # Step 3: Reserve Shipping
            if not self._reserve_shipping():
                self._compensate_from('shipping')
                return False, self.order, 'Shipping reservation failed'

            # Step 4: Confirm Order
            self.order.status = 'confirmed'
            self.order.save()
            self._log_step('confirm_order', 'success', 'Order confirmed')

            publish_event('order.confirmed', {
                'order_id': self.order.id,
                'customer_id': self.order.customer_id,
                'total_amount': str(self.order.total_amount),
            })

            return True, self.order, 'Order confirmed successfully'

        except Exception as e:
            logger.exception(f"Saga failed for order {self.order.id}")
            self._compensate_from('error')
            return False, self.order, str(e)

    def _reserve_payment(self):
        """Step 2: Reserve payment via pay-service."""
        try:
            resp = requests.post(f"{PAY_SERVICE_URL}/payments/", json={
                'order_id': self.order.id,
                'customer_id': self.order.customer_id,
                'amount': str(self.order.total_amount),
                'method': self.order.payment_method,
            }, timeout=5)

            if resp.status_code in (200, 201):
                payment_data = resp.json()
                self.payment_id = payment_data.get('id')
                self.order.status = 'payment_reserved'
                self.order.save()
                self._log_step('reserve_payment', 'success',
                               f'Payment {self.payment_id} reserved')
                publish_event('payment.reserved', {
                    'order_id': self.order.id,
                    'payment_id': self.payment_id,
                })
                return True
            else:
                self._log_step('reserve_payment', 'failed', f'HTTP {resp.status_code}')
                return False
        except requests.RequestException as e:
            self._log_step('reserve_payment', 'failed', str(e))
            return False

    def _reserve_shipping(self):
        """Step 3: Reserve shipping via ship-service."""
        # Check fault simulation
        if _simulate_shipping_failure:
            self._log_step('reserve_shipping', 'failed', 'SIMULATED FAILURE')
            return False

        try:
            resp = requests.post(f"{SHIP_SERVICE_URL}/shipments/", json={
                'order_id': self.order.id,
                'customer_id': self.order.customer_id,
                'address': self.order.shipping_address,
            }, timeout=5)

            if resp.status_code in (200, 201):
                shipment_data = resp.json()
                self.shipment_id = shipment_data.get('id')
                self.order.status = 'shipping_reserved'
                self.order.save()
                self._log_step('reserve_shipping', 'success',
                               f'Shipment {self.shipment_id} reserved')
                publish_event('shipping.reserved', {
                    'order_id': self.order.id,
                    'shipment_id': self.shipment_id,
                })
                return True
            else:
                self._log_step('reserve_shipping', 'failed', f'HTTP {resp.status_code}')
                return False
        except requests.RequestException as e:
            self._log_step('reserve_shipping', 'failed', str(e))
            return False

    def _compensate_from(self, failed_step):
        """Execute compensating transactions in reverse order."""
        logger.info(f"Starting compensation for order {self.order.id} from step: {failed_step}")

        # Compensate shipping if it was reserved
        if failed_step in ('error',) and self.shipment_id:
            self._cancel_shipping()

        # Compensate payment if it was reserved
        if failed_step in ('shipping', 'error') and self.payment_id:
            self._cancel_payment()

        # Mark order as compensation complete
        self.order.status = 'compensation_complete'
        self.order.save()
        self._log_step('compensation', 'complete',
                       f'Compensated from {failed_step}')

        publish_event('order.compensation_complete', {
            'order_id': self.order.id,
            'failed_step': failed_step,
        })

    def _cancel_payment(self):
        """Compensate: Cancel payment reservation."""
        try:
            resp = requests.put(
                f"{PAY_SERVICE_URL}/payments/{self.payment_id}/cancel_reservation/",
                timeout=5
            )
            self._log_step('cancel_payment', 'success' if resp.status_code == 200 else 'failed',
                           f'HTTP {resp.status_code}')
        except requests.RequestException as e:
            self._log_step('cancel_payment', 'failed', str(e))

    def _cancel_shipping(self):
        """Compensate: Cancel shipping reservation."""
        try:
            resp = requests.put(
                f"{SHIP_SERVICE_URL}/shipments/{self.shipment_id}/cancel_reservation/",
                timeout=5
            )
            self._log_step('cancel_shipping', 'success' if resp.status_code == 200 else 'failed',
                           f'HTTP {resp.status_code}')
        except requests.RequestException as e:
            self._log_step('cancel_shipping', 'failed', str(e))
