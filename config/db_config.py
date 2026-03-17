from sqlalchemy.ext.asyncio import async_sessionmaker,create_async_engine,AsyncSession


# 1、创建异步引擎
ASYNC_DATABASE_URL = "mysql+aiomysql://root:2817737@localhost:3306/news_app?charset=utf8"
async_engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=True,  #可选，输出 SQL 日志
    pool_size=10, # 设置连接池活跃的连接数
    max_overflow=20, # 允许额外的连接数
)

# 2、创建异步会话工厂
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,     # 给物流员绑定「仓库专线」：关联fastapi_first数据库
    class_=AsyncSession,   # 限定物流员类型：仅生产异步物流员，适配FastAPI异步特性
    expire_on_commit=False # 物流员特性：办完事儿不失忆，避免重复查询数据库
)

# 3、依赖项：用于获取数据库会话
async def get_db():
   async with AsyncSessionLocal() as session:  # 从工厂领取新的物流员
       try:
           yield session              # 派物流员到前台（路由函数）执行查书操作
           await session.commit()     # 物流员完成操作后，确认结果（查询场景可省略）
       except Exception:
           await session.rollback()   # 操作出错时：撤销物流员的所有操作，避免数据混乱
           raise
       finally:
           await session.close()      # 用完物流员：归还至工厂，释放数据库连接资源

