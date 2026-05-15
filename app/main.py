import sys
import os
from pathlib import Path

# Ensure project root is on sys.path so 'src' package imports work when running Streamlit
project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

import streamlit as st


def main():
    st.title("Sales Analytics Project")
    st.write(
        """
        Đây là project phân tích dữ liệu bán hàng.

        Các phần chính:
        - Revenue Analysis
        - Region + Product Analysis
        - Reseller + Salesperson Analysis
        - AOV Analysis
        """
    )
    st.info("Chọn page ở sidebar bên trái để xem từng phần phân tích.")

if __name__ == "__main__":
    main()