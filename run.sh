#!/bin/bash

# Semantic Retrieval Framework 启动脚本

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查命令是否存在
check_command() {
    if ! command -v $1 &> /dev/null; then
        print_error "命令 $1 未找到，请先安装"
        exit 1
    fi
}

# 显示帮助
show_help() {
    echo "Semantic Retrieval Framework 管理脚本"
    echo ""
    echo "用法: $0 [命令]"
    echo ""
    echo "命令:"
    echo "  start         启动服务（开发模式）"
    echo "  start-prod    启动服务（生产模式）"
    echo "  stop          停止服务"
    echo "  restart       重启服务"
    echo "  status        查看服务状态"
    echo "  install       安装依赖"
    echo "  test         运行测试"
    echo "  lint         代码检查"
    echo "  clean        清理临时文件"
    echo "  help         显示此帮助信息"
    echo ""
}

# 安装依赖
install_deps() {
    print_info "安装依赖..."

    # 检查Python版本
    python_version=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    if [[ $(echo "$python_version < 3.8" | bc) -eq 1 ]]; then
        print_error "需要 Python 3.8 或更高版本，当前版本: $python_version"
        exit 1
    fi

    # 创建虚拟环境（如果不存在）
    if [ ! -d "venv" ]; then
        print_info "创建虚拟环境..."
        python3 -m venv venv
    fi

    # 激活虚拟环境
    source venv/bin/activate

    # 升级pip
    pip install --upgrade pip

    # 安装依赖
    if [ "$1" = "dev" ]; then
        print_info "安装开发依赖..."
        pip install -r requirements-dev.txt
    elif [ "$1" = "full" ]; then
        print_info "安装完整依赖..."
        pip install -r requirements-full.txt
    else
        print_info "安装生产依赖..."
        pip install -r requirements.txt
    fi

    print_success "依赖安装完成"
}

# 启动服务（开发模式）
start_dev() {
    print_info "启动开发服务器..."

    # 检查虚拟环境
    if [ ! -d "venv" ]; then
        print_warning "虚拟环境不存在，正在创建..."
        install_deps
    fi

    # 激活虚拟环境
    source venv/bin/activate

    # 设置环境变量
    export ENV=development
    export DEBUG=true

    # 启动服务
    uvicorn main:app \
        --host 0.0.0.0 \
        --port 8092 \
        --reload \
        --log-level debug
}

# 启动服务（生产模式）
start_prod() {
    print_info "启动生产服务器..."

    # 检查虚拟环境
    if [ ! -d "venv" ]; then
        print_error "虚拟环境不存在，请先运行: $0 install"
        exit 1
    fi

    # 激活虚拟环境
    source venv/bin/activate

    # 设置环境变量
    export ENV=production
    export DEBUG=false

    # 使用gunicorn启动（如果安装了）
    if pip show gunicorn &> /dev/null; then
        gunicorn main:app \
            --workers 4 \
            --worker-class uvicorn.workers.UvicornWorker \
            --bind 0.0.0.0:8092 \
            --log-level info \
            --access-logfile logs/access.log \
            --error-logfile logs/error.log
    else
        print_warning "gunicorn未安装，使用uvicorn启动"
        uvicorn main:app \
            --host 0.0.0.0 \
            --port 8092 \
            --workers 4 \
            --log-level info
    fi
}

# 停止服务
stop_service() {
    print_info "停止服务..."

    # 查找并杀死相关进程
    pids=$(ps aux | grep -E "(uvicorn|gunicorn).*main:app" | grep -v grep | awk '{print $2}')

    if [ -z "$pids" ]; then
        print_warning "未找到运行中的服务"
    else
        for pid in $pids; do
            kill $pid
            print_info "已停止进程: $pid"
        done
        print_success "服务已停止"
    fi
}

# 重启服务
restart_service() {
    stop_service
    sleep 2
    start_prod
}

# 查看服务状态
check_status() {
    print_info "检查服务状态..."

    # 检查进程
    pids=$(ps aux | grep -E "(uvicorn|gunicorn).*main:app" | grep -v grep | awk '{print $2}')

    if [ -z "$pids" ]; then
        print_warning "服务未运行"
    else
        print_success "服务正在运行"
        for pid in $pids; do
            print_info "进程ID: $pid"
        done

        # 检查端口
        if netstat -tuln | grep :8092 > /dev/null; then
            print_success "端口 8092 正在监听"
        else
            print_warning "端口 8092 未监听"
        fi
    fi
}

# 运行测试
run_tests() {
    print_info "运行测试..."

    # 激活虚拟环境
    if [ -d "venv" ]; then
        source venv/bin/activate
    fi

    # 运行pytest
    python -m pytest tests/ -v --cov=.
}

# 代码检查
run_lint() {
    print_info "运行代码检查..."

    # 激活虚拟环境
    if [ -d "venv" ]; then
        source venv/bin/activate
    fi

    # 检查flake8
    if command -v flake8 &> /dev/null; then
        flake8 .
    else
        print_warning "flake8未安装，跳过代码风格检查"
    fi

    # 检查mypy
    if command -v mypy &> /dev/null; then
        mypy .
    else
        print_warning "mypy未安装，跳过类型检查"
    fi

    print_success "代码检查完成"
}

# 清理临时文件
clean_up() {
    print_info "清理临时文件..."

    # 清理Python缓存
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find . -type f -name "*.pyc" -delete
    find . -type f -name "*.pyo" -delete
    find . -type f -name ".coverage" -delete

    # 清理日志文件
    if [ -d "logs" ]; then
        rm -f logs/*.log
    fi

    print_success "清理完成"
}

# 主逻辑
case "$1" in
    "start")
        start_dev
        ;;
    "start-prod")
        start_prod
        ;;
    "stop")
        stop_service
        ;;
    "restart")
        restart_service
        ;;
    "status")
        check_status
        ;;
    "install")
        install_deps $2
        ;;
    "test")
        run_tests
        ;;
    "lint")
        run_lint
        ;;
    "clean")
        clean_up
        ;;
    "help"|"-h"|"--help")
        show_help
        ;;
    *)
        print_error "未知命令: $1"
        echo ""
        show_help
        exit 1
        ;;
esac