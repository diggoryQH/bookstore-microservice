# Bookstore Microservice System

A Domain-Driven Design (DDD) decomposed bookstore application using Django REST Framework and Docker.

## Running

Require Docker and docker-compose.

```bash
docker-compose up --build
```

The system includes the following services:
- **api-gateway** (Port 8000)
- **staff-service** (Port 8001)
- **manager-service** (Port 8002)
- **customer-service** (Port 8003)
- **catalog-service** (Port 8004)
- **book-service** (Port 8005)
- **cart-service** (Port 8006)
- **order-service** (Port 8007)
- **ship-service** (Port 8008)
- **pay-service** (Port 8009)
- **comment-rate-service** (Port 8010)
- **recommender-ai-service** (Port 8011)

Enjoy!
