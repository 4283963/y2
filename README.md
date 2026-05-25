# 小区自助加水机后台系统

模拟小区路边自助加水机的完整后台系统，包含 Java 核心业务后端和 Python 小程序/硬件模拟端。

## 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        居民 (用户)                               │
│              刷卡加水  /  小程序操作                             │
└────────────┬──────────────────────────────┬─────────────────────┘
             │                              │
             ▼                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   water-hardware (Python)                       │
│                   FastAPI :8000                                 │
│  ┌──────────────────┐  ┌──────────────────┐                     │
│  │  小程序 API 路由   │  │  硬件模拟模块      │                     │
│  │  /api/miniapp/*  │  │  /api/hardware/* │                     │
│  └────────┬─────────┘  └────────┬─────────┘                     │
└───────────┼──────────────────────┼──────────────────────────────┘
            │  HTTP / REST API     │
            ▼                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                   water-server (Java)                           │
│                   Spring Boot :8080                             │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    核心业务逻辑                            │   │
│  │  • 卡片管理  • 扣费计算  • 订单流转                        │   │
│  └──────────────────────────┬──────────────────────────────┘   │
│             │                │                │                  │
│             ▼                ▼                ▼                  │
│     ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐      │
│     │   Redis     │  │ PostgreSQL  │  │  价格配置        │      │
│     │  临时状态    │  │  持久化数据   │  │  0.5元/升        │      │
│     └─────────────┘  └─────────────┘  └─────────────────┘      │
└─────────────────────────────────────────────────────────────────┘
```

## 技术栈

### water-server (Java)
- **框架**: Spring Boot 3.2.5
- **数据库**: PostgreSQL 16 (持久化卡片、订单)
- **缓存**: Redis 7 (临时订单状态、TTL 自动过期)
- **ORM**: Spring Data JPA / Hibernate
- **JDK**: 17+

### water-hardware (Python)
- **框架**: FastAPI
- **HTTP客户端**: httpx (异步调用 Java 后端)
- **配置**: Pydantic Settings
- **Python**: 3.10+

## 业务流程

### 1. 办卡
```
POST /api/water/cards?ownerName=张三&initialBalance=100
→ 创建水卡，卡号自动生成 (如 WATER-A1B2C3D4)
→ 初始余额 100 元
```

### 2. 刷卡/小程序加水
```
刷卡 或 小程序点击"开始加水"
    │
    ▼
water-hardware 调用 water-server:
POST /api/water/start
{
    "cardNo": "WATER-A1B2C3D4",
    "machineId": "MACHINE-001"
}
    │
    ├── 校验卡是否存在、是否激活
    ├── 校验余额是否 > 0
    ├── 校验是否有进行中的订单
    ├── 创建订单 (状态: DISPENSING)
    ├── Redis 写入临时状态 (TTL 600秒)
    │
    ▼
返回 "允许出水" + 订单号
```

### 3. 出水 & 扣费
```
水桶装满 (或手动停止)
    │
    ▼
water-hardware 调用 water-server:
POST /api/water/complete
{
    "orderNo": "ORD1716556800AB12",
    "milliliters": 18900
}
    │
    ├── 校验订单存在且状态为 DISPENSING
    ├── 校验 Redis 中的临时状态
    ├── 计算金额: 18900ml = 18.9L × 0.5元/L = 9.45元
    ├── 扣除卡片余额
    ├── 更新订单 (状态: COMPLETED)
    ├── 清除 Redis 临时状态
    │
    ▼
返回扣费成功 + 金额
```

## 目录结构

```
y2/
├── water-server/                    # Java 核心业务后端
│   ├── pom.xml
│   └── src/main/java/com/water/
│       ├── WaterServerApplication.java
│       ├── config/
│       │   └── RedisConfig.java
│       ├── controller/
│       │   └── WaterController.java
│       ├── dto/
│       │   ├── ApiResponse.java
│       │   ├── CardInfoResponse.java
│       │   ├── CompleteWaterRequest.java
│       │   ├── CompleteWaterResponse.java
│       │   ├── StartWaterRequest.java
│       │   └── StartWaterResponse.java
│       ├── entity/
│       │   ├── WaterCard.java
│       │   └── WaterOrder.java
│       ├── exception/
│       │   ├── BusinessException.java
│       │   └── GlobalExceptionHandler.java
│       ├── repository/
│       │   ├── WaterCardRepository.java
│       │   └── WaterOrderRepository.java
│       └── service/
│           ├── WaterService.java
│           └── impl/
│               └── WaterServiceImpl.java
│
├── water-hardware/                   # Python 小程序 & 硬件模拟
│   ├── requirements.txt
│   ├── .env.example
│   └── app/
│       ├── main.py
│       ├── config.py
│       ├── schemas.py
│       ├── hardware.py              # 硬件模拟 (出水/停水)
│       ├── water_server_client.py   # Java 后端 HTTP 客户端
│       └── routers/
│           ├── hardware.py          # 硬件接口 (模拟刷卡)
│           └── miniapp.py           # 小程序 API
│
├── docker-compose.yml               # PostgreSQL + Redis
├── start.sh                         # 一键启动脚本
└── README.md
```

## 快速启动

### 前置条件
- JDK 17+
- Python 3.10+
- Docker Desktop (运行 PostgreSQL & Redis)
- Maven 3.8+

### 方式一：一键启动

```bash
chmod +x start.sh
./start.sh
```

### 方式二：分步启动

#### 1. 启动基础设施

```bash
docker compose up -d postgres redis
```

#### 2. 启动 water-server

```bash
cd water-server
mvn spring-boot:run
```

服务地址: http://localhost:8080

#### 3. 启动 water-hardware

```bash
cd water-hardware
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

服务地址: http://localhost:8000
Swagger 文档: http://localhost:8000/docs

## API 接口

### water-server (Java :8080)

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/water/cards` | 办卡 |
| GET | `/api/water/cards/{cardNo}` | 查询卡信息 |
| POST | `/api/water/start` | 开始加水 (Python 调用) |
| POST | `/api/water/complete` | 完成加水扣费 (Python 调用) |
| POST | `/api/water/cancel/{orderNo}` | 取消订单 |

### water-hardware (Python :8000)

#### 小程序 API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/miniapp/start` | 小程序点击"开始加水" |
| POST | `/api/miniapp/stop` | 小程序点击"停止加水" |
| POST | `/api/miniapp/fill-bucket` | 模拟装满水桶 |
| POST | `/api/miniapp/cancel` | 取消当前订单 |
| GET | `/api/miniapp/card/{cardNo}` | 查询卡余额 |
| GET | `/api/miniapp/machine/status` | 获取机器状态 |

#### 硬件模拟 API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/hardware/swipe-card/{cardNo}` | 模拟刷卡 |
| POST | `/api/hardware/stop` | 手动停止出水 |
| POST | `/api/hardware/fill-bucket` | 模拟水桶装满 |
| POST | `/api/hardware/cancel` | 取消订单 |
| GET | `/api/hardware/status` | 获取机器状态 |
| GET | `/api/hardware/card/{cardNo}` | 查询卡信息 |

## 测试流程示例

### 1. 办卡

```bash
curl -X POST "http://localhost:8080/api/water/cards?ownerName=张三&initialBalance=100"
```

### 2. 小程序开始加水

```bash
curl -X POST "http://localhost:8000/api/miniapp/start" \
  -H "Content-Type: application/json" \
  -d '{"card_no": "WATER-XXXXXXXX"}'
```

### 3. 查询机器状态 (出水中)

```bash
curl "http://localhost:8000/api/miniapp/machine/status"
```

### 4. 模拟装满水桶 (18.9L 标准桶)

```bash
curl -X POST "http://localhost:8000/api/miniapp/fill-bucket?bucket_capacity_ml=18900"
```

### 5. 查询卡余额

```bash
curl "http://localhost:8000/api/miniapp/card/WATER-XXXXXXXX"
```

## 配置说明

### water-server (application.yml)

```yaml
water:
  price-per-liter: 0.50        # 每升水价格
  pending-order-ttl-seconds: 600  # 临时订单 Redis 过期时间
  card-prefix: "WATER-"        # 卡号前缀
```

### water-hardware (.env)

```env
WATER_SERVER_URL=http://localhost:8080   # Java 后端地址
MACHINE_ID=MACHINE-001                    # 机器编号
FLOW_RATE_ML_PER_SEC=500                  # 模拟出水速度 (ml/s)
```

## 数据库表结构

### water_cards (水卡表)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | BIGINT | 主键 |
| card_no | VARCHAR(32) | 卡号 (唯一) |
| balance | DECIMAL(10,2) | 余额 |
| owner_name | VARCHAR(64) | 持卡人姓名 |
| active | BOOLEAN | 是否激活 |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 更新时间 |

### water_orders (订单表)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | BIGINT | 主键 |
| order_no | VARCHAR(64) | 订单号 (唯一) |
| card_no | VARCHAR(32) | 卡号 |
| machine_id | VARCHAR(32) | 机器编号 |
| status | VARCHAR(20) | 状态 (PENDING/DISPENSING/COMPLETED/CANCELLED/FAILED) |
| total_amount | DECIMAL(10,2) | 扣费金额 |
| milliliters | INTEGER | 出水毫升数 |
| created_at | TIMESTAMP | 创建时间 |
| completed_at | TIMESTAMP | 完成时间 |
| remark | VARCHAR(256) | 备注 |

## Redis Key 设计

| Key | 类型 | TTL | 说明 |
|-----|------|-----|------|
| `water:pending:{orderNo}` | String | 600s | 进行中的订单临时状态 |
