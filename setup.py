from pathlib import Path
from setuptools import find_packages, setup

readme_path = Path(__file__).parent / "README.md"
long_description = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""

setup(
    name="betterbeeswarm",
    version="1.0.1",
    packages=find_packages(exclude=("tests", "tests.*")),
    python_requires=">=3.10",
    install_requires=[
        "seaborn>=0.13",
    ],
    description="Faster drop-in seaborn Beeswarm with configurable overflow handling",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="tvarovski (Jerzy Twarowski)",
    author_email="tvarovski1@gmail.com",
    url="https://github.com/tvarovski/BetterBeeswarm",
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
)
