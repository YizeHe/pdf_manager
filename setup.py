"""PDFCLI 安装配置"""
from setuptools import setup, find_packages
import os

# 读取版本号
version = {}
with open(os.path.join('pdfcli', '__init__.py')) as f:
    exec(f.read(), version)

# 读取依赖
with open('requirements.txt') as f:
    install_requires = [
        line.strip() for line in f
        if line.strip() and not line.startswith('#')
    ]

setup(
    name='pdfcli',
    version=version.get('__version__', '1.0.0'),
    description='PDFCLI - 全能PDF命令行工具，224项专业功能，对标Adobe Acrobat',
    author='PDFCLI Team',
    python_requires='>=3.9',
    packages=find_packages(),
    install_requires=install_requires,
    entry_points={
        'console_scripts': [
            'pdfcli=pdfcli.main:main',
        ],
    },
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: End Users/Desktop',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Topic :: Utilities',
    ],
)
