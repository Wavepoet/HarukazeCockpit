"""Administrative CLI utility for resetting user passwords offline."""

from __future__ import annotations

import argparse
import asyncio
import getpass
import sys

from sqlalchemy import select

from app.core.auth_security import hash_password, validate_password_complexity
from app.db.session import async_session_maker
from app.models.user import User


async def reset_admin_password(username: str, password: str) -> bool:
    """Reset password for specified user or root admin."""
    # 1. Validate complexity
    valid, msg = validate_password_complexity(password)
    if not valid:
        print(f"[ERROR] 密码复杂度校验失败: {msg}", file=sys.stderr)
        return False

    async with async_session_maker() as session:
        result = await session.execute(select(User).where(User.username == username))
        user = result.scalar_one_or_none()

        hashed = hash_password(password)
        if user is None:
            # If user does not exist and username is admin, offer to create it
            print(f"[INFO] 用户 '{username}' 不存在，正在直接创建该管理员账号...")
            user = User(
                username=username,
                hashed_password=hashed,
                role="admin",
                is_active=True,
            )
            session.add(user)
        else:
            user.hashed_password = hashed
            user.is_active = True
            print(f"[INFO] 正在为用户 '{username}' (角色: {user.role}) 重置密码...")

        await session.commit()
        print(f"[SUCCESS] 用户 '{username}' 密码已成功重置！")
        return True


def main() -> None:
    parser = argparse.ArgumentParser(
        description="HarukazeCockpit 本地离线管理员密码重置工具"
    )
    parser.add_argument(
        "--username",
        "-u",
        default="admin",
        help="目标管理员用户名 (默认为 admin)",
    )
    parser.add_argument(
        "--password",
        "-p",
        help="新密码 (若未提供则通过交互式无回显提示输入)",
    )

    args = parser.parse_args()

    username = args.username
    password = args.password

    if not password:
        password = getpass.getpass(f"请输入 '{username}' 的新密码: ")
        confirm_password = getpass.getpass("请再次输入确认密码: ")
        if password != confirm_password:
            print("[ERROR] 两次输入的密码不一致！", file=sys.stderr)
            sys.exit(1)

    if not password:
        print("[ERROR] 密码不能为空！", file=sys.stderr)
        sys.exit(1)

    success = asyncio.run(reset_admin_password(username, password))
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()
