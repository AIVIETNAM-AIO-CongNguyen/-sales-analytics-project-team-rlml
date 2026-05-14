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