@echo off
REM ============================================
REM  StatsCalculator - GitHub 远程仓库设置脚本
REM  请先修改下面的仓库地址为你自己的仓库
REM ============================================

REM --- 配置你的 GitHub 信息 ---
set GITHUB_USER=YOUR_GITHUB_USERNAME
set REPO_NAME=stats-calculator

REM --- 添加远程仓库 ---
git remote add origin https://github.com/%GITHUB_USER%/%REPO_NAME%.git

REM --- 推送代码 ---
git push -u origin master

echo.
echo 完成！如果推送失败，请：
echo 1. 先在 GitHub 上创建空仓库：https://github.com/new
echo 2. 仓库名：%REPO_NAME%
echo 3. 不要勾选 README/LICENSE/.gitignore（项目中已包含）
echo 4. 重新运行本脚本
pause