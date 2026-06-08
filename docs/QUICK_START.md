# LazzyTool 快速入门

## 安装

### 自动安装（推荐）

```bash
# 下载并运行安装脚本
curl -fsSL https://raw.githubusercontent.com/user/lazzytool/main/install.sh | bash

# 或手动下载安装
git clone https://github.com/user/lazzytool.git
cd lazzytool
bash install.sh
```

### 手动安装

```bash
# 1. 安装依赖
pkg install python proot tar
pip install requests tqdm rich questionary pyyaml

# 2. 克隆项目
git clone https://github.com/user/lazzytool.git
cd lazzytool

# 3. 创建软链接
ln -s $PWD/src/main.py $PREFIX/bin/lazzytool
chmod +x $PREFIX/bin/lazzytool
```

## 使用方法

### TUI 界面（推荐新手）

直接运行，无需参数：

```bash
lazzytool
```

然后使用数字键选择菜单项。

### CLI 界面（推荐高级用户）

#### 1. 查看帮助

```bash
lazzytool --help
lazzytool create --help
```

#### 2. 创建环境

```bash
# 创建名为 ubuntu 的 Ubuntu 22.04 环境
lazzytool create -n ubuntu -d ubuntu-22.04

# 创建名为 debian 的 Debian 12 环境
lazzytool create -n debian -d debian-12

# 强制覆盖已存在的环境
lazzytool create -n ubuntu -d ubuntu-22.04 -f
```

#### 3. 启动环境

```bash
# 启动环境
lazzytool start -n ubuntu

# 手动进入环境
proot -r ~/.lazzytool/environments/ubuntu -w /root -0 /bin/bash
```

#### 4. 停止环境

```bash
lazzytool stop -n ubuntu
```

#### 5. 删除环境

```bash
# 删除环境（需要确认）
lazzytool delete -n ubuntu

# 强制删除
lazzytool delete -n ubuntu -f
```

#### 6. 列出环境

```bash
# 以表格形式列出
lazzytool list

# 以 JSON 格式输出
lazzytool list --format json

# 简单格式
lazzytool list --format simple
```

#### 7. 导出环境

```bash
# 导出为压缩文件
lazzytool export -n ubuntu -o ~/ubuntu-backup.tar.gz

# 导出为未压缩的 tar
lazzytool export -n ubuntu -o ~/ubuntu-backup.tar --no-compress
```

#### 8. 导入环境

```bash
# 导入环境
lazzytool import -f ~/ubuntu-backup.tar.gz

# 指定新名称
lazzytool import -f ~/ubuntu-backup.tar.gz -n ubuntu-restored

# 强制覆盖
lazzytool import -f ~/ubuntu-backup.tar.gz -n ubuntu -F
```

#### 9. 查看支持的发行版

```bash
lazzytool list-distros
```

## 常用场景

### 场景 1：Python 开发环境

```bash
# 创建 Ubuntu 环境
lazzytool create -n pydev -d ubuntu-22.04

# 启动并安装 Python 开发工具
lazzytool start -n pydev
proot -r ~/.lazzytool/environments/pydev -0 /bin/bash

# 在环境中执行
apt update
apt install -y python3 python3-pip python3-venv git
```

### 场景 2：备份开发环境

```bash
# 导出环境
lazzytool export -n pydev -o /sdcard/pydev-backup.tar.gz

# 在新设备上导入
lazzytool import -f /sdcard/pydev-backup.tar.gz
```

### 场景 3：多环境管理

```bash
# 创建多个环境
lazzytool create -n ubuntu -d ubuntu-22.04
lazzytool create -n arch -d archlinux
lazzytool create -n alpine -d alpine-3.19

# 查看所有环境
lazzytool list

# 切换到不同环境
lazzytool start -n ubuntu
# ... 使用完毕后
lazzytool stop -n ubuntu
lazzytool start -n arch
```

## 配置

### 修改镜像源

编辑配置文件：

```bash
nano ~/.lazzytool/config.json
```

修改 mirrors 部分：

```json
{
  "mirrors": {
    "ubuntu": "https://mirrors.tuna.tsinghua.edu.cn/ubuntu-ports",
    "debian": "https://mirrors.tuna.tsinghua.edu.cn/debian"
  }
}
```

### 修改下载目录

```json
{
  "download_dir": "/sdcard/Download"
}
```

## 故障排查

### 问题：下载速度慢

**解决方法**：更换镜像源

```bash
nano ~/.lazzytool/config.json
```

使用国内镜像源。

### 问题：空间不足

**解决方法**：清理旧环境

```bash
# 查看环境大小
lazzytool list

# 删除不用的环境
lazzytool delete -n old-env
```

### 问题：无法启动环境

**解决方法**：

1. 检查 proot 是否安装
```bash
which proot
```

2. 手动测试启动
```bash
proot -r ~/.lazzytool/environments/ubuntu -0 /bin/bash
```

3. 查看日志
```bash
cat ~/.lazzytool/logs/lazzytool.log
```

## 下一步

- 阅读完整文档：`.monkeycode/specs/proot-env-manager/design.md`
- 开发者指南：`docs/DEVELOPER_GUIDE.md`
- 报告问题：GitHub Issues
- 贡献代码：Pull Requests
