#!/bin/bash
echo "========================================="
echo "  小区自助加水机后台 - 一键启动脚本"
echo "========================================="
echo ""

echo "检查 Docker 是否安装..."
if ! command -v docker &> /dev/null; then
    echo "❌ 请先安装 Docker Desktop"
    exit 1
fi

echo "检查 Java 是否安装..."
if ! command -v java &> /dev/null; then
    echo "❌ 请先安装 JDK 17+"
    exit 1
fi

echo ""
echo "🚀 启动 PostgreSQL 和 Redis..."
docker compose up -d postgres redis

echo "⏳ 等待 PostgreSQL 和 Redis 就绪..."
sleep 5

echo ""
echo "📦 启动 water-server (Java Spring Boot)..."
cd water-server
mvn spring-boot:run &
WATER_SERVER_PID=$!
cd ..

echo "⏳ 等待 water-server 就绪 (30秒)..."
sleep 30

echo ""
echo "🐍 启动 water-hardware (Python FastAPI)..."
cd water-hardware
pip install -r requirements.txt -q
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
WATER_HARDWARE_PID=$!
cd ..

echo ""
echo "========================================="
echo "✅ 所有服务已启动!"
echo ""
echo "  water-server (Java):   http://localhost:8080"
echo "  water-hardware (Python): http://localhost:8000"
echo "  Swagger 文档:          http://localhost:8000/docs"
echo ""
echo "  PostgreSQL:  localhost:5432  (数据库: water_db)"
echo "  Redis:       localhost:6379"
echo "========================================="
echo ""
echo "按 Ctrl+C 停止所有服务"
trap "kill $WATER_SERVER_PID $WATER_HARDWARE_PID 2>/dev/null; docker compose down" SIGINT SIGTERM

wait
