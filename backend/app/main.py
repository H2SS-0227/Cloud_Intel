"""
智能云市场情报看板 - FastAPI 后端主入口
集成信息清洗、打分、反馈学习引擎
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import aiosqlite

from .database import init_db, DB_PATH
from .routers import news, feedback, dashboard


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化数据库
    await init_db()

    # 注入种子数据
    async with aiosqlite.connect(DB_PATH) as db:
        from .seed_data import seed_database
        result = await seed_database(db)
        print(f"[Seed] {result}")

    yield
    # 关闭时清理资源


app = FastAPI(
    title="智能云市场情报看板 API",
    description="集成信息清洗、多维度打分、用户反馈学习的云厂商情报管理系统",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(news.router)
app.include_router(feedback.router)
app.include_router(dashboard.router)


@app.get("/")
async def root():
    return {
        "name": "智能云市场情报看板 API",
        "version": "2.0.0",
        "status": "running",
        "docs": "/docs",
        "modules": [
            "资讯管理 (/api/news)",
            "反馈系统 (/api/feedback)",
            "仪表盘 (/api/dashboard)",
            "时间轴 (/api/timeline)",
            "策略建议 (/api/strategies)",
            "市场数据 (/api/market-data)",
        ]
    }


@app.get("/api/health")
async def health():
    return {"status": "healthy"}
