from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from schemas.users import UserRequest, UserAuthResponse, UserInfoResponse, UserUpdateRequest, UserChangePasswordRequest

from config.db_config import get_db
from crud import users
from utils.response import success_response
from utils.auth import get_current_user
from models.users import User

router = APIRouter(prefix="/api/user", tags=["users"])


@router.post("/register")
async def register(user_data: UserRequest,db:AsyncSession = Depends(get_db)):  # 用户信息 和 db
    # 注册逻辑: 验证用户是否存在 -> 创建用户 → 生成 Token → 响应结果
    existing_user = await users.get_users_by_username(db, user_data.username)
    if existing_user:
        """
        如果existing_user是None说明数据库中没有这个用户
        如果是True,那么说明这个用户已经存在了
        """
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="用户已存在")
    user = await users.create_user(db, user_data) # ORM对象
    token = await users.create_token(db,user.id)

    # return {
    #   "code": 200,
    #   "message": "注册成功",
    #   "data": {
    #     "token": token,
    #     "userInfo": {
    #       "id": user.id,
    #       "username": user.username,
    #       "bio": user.bio,
    #       "avatar": user.avatar
    #     }
    #   }
    # }
    """
    为什么要用 Pydantic 这么大费周章地定义类？
    1、当用户调用 /register 接口时，如果他传的是 {"username": 123, "pwd": "123"}（注意：username 是数字，password 写成了 pwd）：
    2、不用你写代码，FastAPI 会自动结合 Pydantic 拦截请求，返回 422 错误，告诉你 “字段类型不对”、“缺少 password 字段”。
    3、如果你手动写 if username is None、if not isinstance(username, str)，代码会又臭又长。
    
    4、自动把 “数据库对象” 变成 “API 返回对象”：保护敏感数据
    5、数据库里的 user 对象（ORM 对象）通常包含 password（加密后的）、is_deleted 等敏感或前端不需要的字段。
    """


    """
    model_validate 的作用：把数据库 ORM 对象转换成标准的 Pydantic 对象，顺便做数据校验。
    """
    response_data = UserAuthResponse(token=token, user_info=UserInfoResponse.model_validate(user))
    return success_response(message="注册成功", data=response_data)


@router.post("/login")
async def login(user_data: UserRequest,db:AsyncSession = Depends(get_db)):
    # 登录逻辑: 验证用户是否存在 -> 验证密码 -> 生成 Token → 响应结果
    user = await users.authenticate_user(db,user_data.username,user_data.password)
    if not user:  # user为None，说明要么不存在，要么密码输入错误
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="用户名或密码错误")
    token = await users.create_token(db,user.id)
    response_data = UserAuthResponse(token=token, user_info=UserInfoResponse.model_validate(user))
    return success_response(message="登录成功啦", data=response_data)

# 获取用户信息
# 查Tokeh查用户 → 封装crud → 功能整合成一个工具函数 → 路由导入使用:依赖注入
@router.get("/info")
async def get_user_info(user: User = Depends(get_current_user)):
    return success_response(message="获取用户信息成功", data=UserInfoResponse.model_validate(user))

# 修改用户信息
# 验证Token → 更新(用户输入数据 put提交 → 请求体参数 → 定义Pydantic模型类) → 响应结果
# 参数: 用户输入的 + 验证Token的 + db(调用更新的方法)
@router.put("/update")
async def update_user_info(
    user_data: UserUpdateRequest,
    user: User = Depends(get_current_user), # 验证 Token 查询用户，返回用户
    db:AsyncSession = Depends(get_db)
):
    user = await users.update_user(db, user.username, user_data)
    return success_response(message="更新用户信息成功", data=UserInfoResponse.model_validate(user))

@router.put("/password")
async def update_password(
    password_data: UserChangePasswordRequest,
    user: User = Depends(get_current_user),
    db:AsyncSession = Depends(get_db)
):
    res_change_pwd = await users.change_password(db, user, password_data.old_password, password_data.new_password)
    if not res_change_pwd:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="修改密码失败，请稍后再试")
    return success_response(message="修改密码成功", data=UserInfoResponse.model_validate(user))

