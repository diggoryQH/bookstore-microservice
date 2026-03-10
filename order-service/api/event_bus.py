"""
Event Bus — Lightweight wrapper around RabbitMQ using pika.
Used by services to publish domain events asynchronously.
"""
import json, logging, os, pika

logger = logging.getLogger(__name__)

RABBITMQ_HOST = os.environ.get('RABBITMQ_HOST', 'rabbitmq')
RABBITMQ_PORT = int(os.environ.get('RABBITMQ_PORT', '5672'))
EXCHANGE_NAME = 'bookstore_events'


def _get_connection():
    try:
        credentials = pika.PlainCredentials('guest', 'guest')
        params = pika.ConnectionParameters(
            host=RABBITMQ_HOST,
            port=RABBITMQ_PORT,
            credentials=credentials,
            connection_attempts=3,
            retry_delay=2,
        )
        return pika.BlockingConnection(params)
    except Exception as e:
        logger.error(f"RabbitMQ connection failed: {e}")
        return None


def publish_event(event_type, data):
    """
    Publish an event to the bookstore_events exchange.
    event_type: e.g. 'order.created', 'order.confirmed', 'payment.reserved'
    data: dict payload
    """
    connection = _get_connection()
    if connection is None:
        logger.warning(f"Could not publish event {event_type}: no RabbitMQ connection")
        return False

    try:
        channel = connection.channel()
        channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='topic', durable=True)

        message = json.dumps({
            'event_type': event_type,
            'data': data,
        })

        channel.basic_publish(
            exchange=EXCHANGE_NAME,
            routing_key=event_type,
            body=message,
            properties=pika.BasicProperties(
                delivery_mode=2,  # persistent
                content_type='application/json',
            )
        )
        logger.info(f"Published event: {event_type}")
        return True
    except Exception as e:
        logger.error(f"Failed to publish event {event_type}: {e}")
        return False
    finally:
        try:
            connection.close()
        except Exception:
            pass
