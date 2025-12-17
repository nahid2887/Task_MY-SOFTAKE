# Inventory Reservation System

A Django-based inventory management system with stock reservations, order state machine, and audit logging.

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL (for production) or SQLite (for development)
- Redis (for Celery - optional)

### Installation

```bash
# Clone repository
git clone <your-repo-url>
cd inventory-system

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Run tests
python manage.py test

# Start server
python manage.py runserver
```

### Docker Setup (Recommended)

```bash
# Start all services
docker-compose up -d

# Run migrations
docker-compose exec web python manage.py migrate

# Run tests
docker-compose exec web python manage.py test
```

---

## 📋 Features Overview

| Task | Feature | Status |
|------|---------|--------|
| 1 | Inventory Reservation with DB Locking | ✅ |
| 2 | Order State Machine (No If-Else) | ✅ |
| 3 | Concurrency Chaos Test | ✅ |
| 4 | Performance Optimization | ✅ |
| 5 | Audit Log (Explicit, No Signals) | ✅ |
| 6 | Design Questions | ✅ |

---

## 📡 API Endpoints

### Products
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/products/` | List all products |
| POST | `/api/products/` | Create product |
| GET | `/api/products/{id}/` | Get product detail |
| GET | `/api/products/{id}/stock/` | Get stock summary |

### Reservations
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/reservations/` | List reservations |
| POST | `/api/reservations/` | Create reservation (10 min expiry) |
| GET | `/api/reservations/{id}/` | Get reservation detail |
| POST | `/api/reservations/{id}/cancel/` | Cancel reservation |
| POST | `/api/reservations/{id}/confirm/` | Confirm reservation |

### Orders
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/orders/` | List orders (with filters/pagination) |
| POST | `/api/orders/` | Create order |
| GET | `/api/orders/{id}/` | Get order detail |
| POST | `/api/orders/{id}/update_status/` | Update order status |
| POST | `/api/orders/{id}/confirm/` | Confirm order |
| POST | `/api/orders/{id}/cancel/` | Cancel order |

### Audit Logs
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/audit-logs/` | List audit logs |
| GET | `/api/audit-logs/{id}/` | Get audit log detail |

---

## 🔒 Task 1: Inventory Reservation System

### Stock Invariant
```
available_stock + reserved_stock = total_stock (ALWAYS)
```

### Concurrency Handling
Uses `select_for_update()` with `transaction.atomic()` to prevent race conditions:

```python
@transaction.atomic
def create_reservation(product_id: int, quantity: int):
    # Lock the product row
    product = Product.objects.select_for_update().get(id=product_id)
    
    if product.available_stock < quantity:
        raise InsufficientStockError()
    
    product.available_stock -= quantity
    product.reserved_stock += quantity
    product.save()
```

### Reservation Expiration Cleanup

**Option A: Celery Beat (Recommended for Production)**
```bash
# Start Celery worker
celery -A config worker -l info

# Start Celery beat scheduler
celery -A config beat -l info
```

**Option B: Management Command + Cron**
```bash
# Manual cleanup
python manage.py cleanup_expired_reservations

# Cron setup (every minute)
* * * * * cd /path/to/project && python manage.py cleanup_expired_reservations
```

---

## 🔄 Task 2: Order State Machine

### Transition Map (No If-Else!)

```python
TRANSITION_MAP = {
    'pending':    ['confirmed', 'cancelled'],
    'confirmed':  ['processing', 'cancelled'],
    'processing': ['shipped'],          # Cannot cancel
    'shipped':    ['delivered'],         # Cannot cancel
    'delivered':  [],                    # Immutable
    'cancelled':  [],                    # Terminal
}
```

### State Diagram
```
                    ┌──────────────┐
                    │   PENDING    │
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
              ▼            │            ▼
       ┌──────────┐        │     ┌───────────┐
       │CANCELLED │◄───────┤     │ CONFIRMED │
       └──────────┘        │     └─────┬─────┘
              ▲            │           │
              │            │           ▼
              │            │    ┌───────────┐
              └────────────┤    │PROCESSING │
                           │    └─────┬─────┘
                           │          │
                           │          ▼
                           │    ┌───────────┐
                           │    │  SHIPPED  │
                           │    └─────┬─────┘
                           │          │
                           │          ▼
                           │    ┌───────────┐
                           │    │ DELIVERED │ (Immutable)
                           │    └───────────┘
```

---

## 🔥 Task 3: Concurrency Chaos Test

### Running the Test
```bash
# Via script
python scripts/chaos_test.py

# Via make
make chaos-test
```

### Expected Output
```
============================================================
CONCURRENCY CHAOS TEST
============================================================

Configuration:
  - Initial stock: 5
  - Concurrent requests: 50
  - Expected successes: 5
  - Expected failures: 45

--- RESULTS ---
✓ Succeeded: 5
✗ Failed: 45

--- VALIDATION ---
✓ PASS: Exactly 5 reservations succeeded
✓ PASS: Available stock is 0
✓ PASS: Reserved stock equals 5
✓ PASS: Stock invariant holds
✓ PASS: Available stock never went negative

ALL TESTS PASSED! ✓
```

---

## ⚡ Task 4: Performance Optimization

### Indexes Added

| Table | Index | Why |
|-------|-------|-----|
| `orders` | `status` | Filter by order status |
| `orders` | `created_at` | Date range queries |
| `orders` | `total_amount` | Amount filtering |
| `orders` | `(status, created_at)` | Combined status + date filter |
| `orders` | `(created_at, total_amount)` | Sorting optimization |

### Query Optimization

```python
# Using prefetch_related to prevent N+1 queries
Order.objects.prefetch_related(
    'items',           # Prefetch order items
    'items__product'   # Prefetch products for items
).order_by('-created_at')
```

**Before optimization:** `n + 1` queries (1 for orders + n for items)  
**After optimization:** `3` queries (orders, items, products)

### Cursor Pagination

Cursor pagination is used instead of offset pagination because:
1. **O(1) performance** - No COUNT(*) query needed
2. **Stable results** - Works correctly when data changes
3. **Better for large datasets** - Doesn't slow down on later pages

---

## 📝 Task 5: Audit Log

### Why Explicit Logging (Not Signals)?

1. **Full Control**: We decide exactly what gets logged
2. **Context Available**: Can include actor, request_id, etc.
3. **Clear Code Flow**: Easy to trace what triggers logging
4. **Testable**: Easy to test logging behavior
5. **No Surprises**: Signals can fire unexpectedly

### What's Logged

| Action | Object | Trigger |
|--------|--------|---------|
| reservation_created | Reservation | ReservationService.create_reservation |
| reservation_confirmed | Reservation | ReservationService.confirm_reservation |
| reservation_cancelled | Reservation | ReservationService.cancel_reservation |
| reservation_expired | Reservation | ReservationService.expire_reservation |
| order_created | Order | OrderService.create_order |
| order_status_changed | Order | OrderService.update_status |

---

## 🎨 Task 6: Design Questions

### 1. Crash Recovery After Reservation

**Scenario**: System crashes after stock is reserved but before reservation record is created.

**Solution**: Use `transaction.atomic()` to ensure atomicity:

```python
@transaction.atomic
def create_reservation():
    product = Product.objects.select_for_update().get(id=product_id)
    product.available_stock -= quantity  # Step 1
    product.save()
    reservation = Reservation.objects.create(...)  # Step 2
```

**Trade-offs**:
| Approach | Pros | Cons |
|----------|------|------|
| Transaction Atomic | All-or-nothing, simple | Holds lock longer |
| Saga Pattern | Distributed, scalable | Complex, eventual consistency |
| Two-Phase Commit | Strong consistency | Performance overhead |

**My Choice**: Transaction atomic - simpler, sufficient for single-DB scenarios.

---

### 2. Cleanup Strategy + Frequency

**Strategy**: Celery Beat running every 60 seconds

**Why 60 seconds?**
- Reservations expire after 10 minutes
- 60-second cleanup ensures max 1-minute delay after expiry
- Low overhead (single query to find expired)

**Alternative: Lazy cleanup on read**
```python
def get_reservation(id):
    reservation = Reservation.objects.get(id=id)
    if reservation.is_expired:
        ReservationService.expire_reservation(id)
```

**Trade-offs**:
| Strategy | Pros | Cons |
|----------|------|------|
| Scheduled (Celery) | Predictable, immediate | Requires Celery setup |
| Lazy on read | No background job | Expired items visible briefly |
| Database trigger | Real-time | DB-specific, harder to debug |

---

### 3. Multi-Warehouse Design Choices

**Proposed Schema**:
```python
class Warehouse(models.Model):
    name = models.CharField(max_length=255)
    location = models.CharField(max_length=255)

class WarehouseStock(models.Model):
    warehouse = models.ForeignKey(Warehouse)
    product = models.ForeignKey(Product)
    available_stock = models.IntegerField()
    reserved_stock = models.IntegerField()
    
    class Meta:
        unique_together = ['warehouse', 'product']
```

**Allocation Strategy Options**:

| Strategy | Description | When to Use |
|----------|-------------|-------------|
| Nearest | Allocate from closest warehouse | Minimize shipping time |
| Most Stock | Allocate from warehouse with most stock | Balance inventory |
| Cheapest | Allocate from cheapest shipping location | Minimize cost |
| Split | Split across warehouses | When no single warehouse has enough |

**Trade-offs**:
- **Single warehouse lock**: Simple but limits throughput
- **Per-warehouse locks**: Better concurrency but complex reservation logic
- **Eventual consistency**: Best throughput but may oversell briefly

---

### 4. Caching Strategy

**What to Cache**:
| Data | Cache | TTL | Reason |
|------|-------|-----|--------|
| Product details | ✅ Redis | 5 min | Read-heavy, rarely changes |
| Stock counts | ⚠️ Careful | 10 sec | Changes frequently |
| Order list | ❌ No | - | User-specific, changes often |
| Audit logs | ❌ No | - | Append-only, rarely read |

**Cache Invalidation Strategy**:

```python
# Write-through cache
def update_product(product_id, data):
    product = Product.objects.get(id=product_id)
    product.update(**data)
    cache.delete(f'product:{product_id}')  # Invalidate

# Read-through cache
def get_product(product_id):
    cached = cache.get(f'product:{product_id}')
    if cached:
        return cached
    product = Product.objects.get(id=product_id)
    cache.set(f'product:{product_id}', product, timeout=300)
    return product
```

**Why NOT cache stock?**
- Stock changes on every reservation
- Risk of overselling with stale cache
- If caching, use very short TTL (10 seconds)

---

## 🔀 Flow Diagram: Reservation → Confirm → Deduct → Audit

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    RESERVATION → ORDER FLOW                                  │
└─────────────────────────────────────────────────────────────────────────────┘

User                    API                     Service                  Database
 │                       │                         │                        │
 │ POST /reservations/   │                         │                        │
 │──────────────────────>│                         │                        │
 │                       │  create_reservation()   │                        │
 │                       │────────────────────────>│                        │
 │                       │                         │ BEGIN TRANSACTION      │
 │                       │                         │───────────────────────>│
 │                       │                         │                        │
 │                       │                         │ SELECT ... FOR UPDATE  │
 │                       │                         │───────────────────────>│
 │                       │                         │     (Lock product)     │
 │                       │                         │<───────────────────────│
 │                       │                         │                        │
 │                       │                         │ UPDATE product SET     │
 │                       │                         │   available -= qty     │
 │                       │                         │   reserved += qty      │
 │                       │                         │───────────────────────>│
 │                       │                         │                        │
 │                       │                         │ INSERT reservation     │
 │                       │                         │───────────────────────>│
 │                       │                         │                        │
 │                       │                         │ INSERT audit_log       │
 │                       │                         │   (RESERVATION_CREATED)│
 │                       │                         │───────────────────────>│
 │                       │                         │                        │
 │                       │                         │ COMMIT                 │
 │                       │                         │───────────────────────>│
 │ 201 Created           │                         │                        │
 │<──────────────────────│                         │                        │
 │                       │                         │                        │
 │ POST /reservations/   │                         │                        │
 │      {id}/confirm/    │                         │                        │
 │──────────────────────>│                         │                        │
 │                       │ confirm_reservation()   │                        │
 │                       │────────────────────────>│                        │
 │                       │                         │ BEGIN TRANSACTION      │
 │                       │                         │───────────────────────>│
 │                       │                         │                        │
 │                       │                         │ SELECT ... FOR UPDATE  │
 │                       │                         │───────────────────────>│
 │                       │                         │                        │
 │                       │                         │ UPDATE product SET     │
 │                       │                         │   reserved -= qty      │
 │                       │                         │   total -= qty         │
 │                       │                         │───────────────────────>│
 │                       │                         │                        │
 │                       │                         │ UPDATE reservation     │
 │                       │                         │   status = CONFIRMED   │
 │                       │                         │───────────────────────>│
 │                       │                         │                        │
 │                       │                         │ INSERT audit_log       │
 │                       │                         │ (RESERVATION_CONFIRMED)│
 │                       │                         │───────────────────────>│
 │                       │                         │                        │
 │                       │                         │ COMMIT                 │
 │                       │                         │───────────────────────>│
 │ 200 OK                │                         │                        │
 │<──────────────────────│                         │                        │
 │                       │                         │                        │
```

---

## 🧪 Running Tests

```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test apps.products
python manage.py test apps.reservations
python manage.py test apps.orders
python manage.py test apps.audit

# Run with verbosity
python manage.py test -v 2

# Run chaos test
python scripts/chaos_test.py
```

### Test Coverage

| Test | Description |
|------|-------------|
| `test_create_product_with_stock` | Product creation with stock |
| `test_stock_invariant_violation_raises_error` | Stock invariant validation |
| `test_create_reservation_success` | Successful reservation |
| `test_create_reservation_insufficient_stock` | Insufficient stock error |
| `test_cancel_reservation_releases_stock` | Stock release on cancel |
| `test_concurrent_reservations_no_overselling` | Concurrency safety |
| `test_valid_transition_*` | Valid state transitions |
| `test_invalid_transition_*` | Invalid state transitions |
| `test_cannot_cancel_shipped_order` | Business rule enforcement |
| `test_*_logged` | Audit logging verification |

---

## 📁 Project Structure

```
inventory-system/
├── config/
│   ├── settings.py        # Django settings
│   ├── urls.py            # Root URL config
│   ├── celery.py          # Celery configuration
│   ├── middleware.py      # Request ID middleware
│   └── exceptions.py      # Custom exception handler
├── apps/
│   ├── products/          # Product & stock management
│   ├── reservations/      # Reservation system
│   ├── orders/            # Order state machine
│   └── audit/             # Audit logging
├── scripts/
│   └── chaos_test.py      # Concurrency test
├── docker-compose.yml     # Docker setup
├── Makefile               # Common commands
└── requirements.txt       # Dependencies
```

---

## 📜 License

MIT License
