import streamlit as st
import sqlite3
import os

# Ensure database folder exists
os.makedirs("database", exist_ok=True)

conn = sqlite3.connect("database/users.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
    username TEXT,
    password TEXT
)
""")

conn.commit()


def login():

    st.title("🔐 Login")

    username = st.text_input("Username", key="login_user")
    password = st.text_input("Password", type="password", key="login_pass")

    if st.button("Login"):

        cursor.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        )

        result = cursor.fetchone()

        if result:

            st.session_state.logged_in = True
            st.session_state.username = username

            st.success("Login successful")
            st.rerun()

        else:
            st.error("Invalid username or password")


def signup():

    st.title("📝 Create Account")

    username = st.text_input("Choose Username", key="signup_user")
    password = st.text_input("Choose Password", type="password", key="signup_pass")

    if st.button("Create Account"):

        if username and password:

            cursor.execute(
                "INSERT INTO users VALUES (?,?)",
                (username, password)
            )

            conn.commit()

            st.success("Account created successfully! Now login.")

        else:
            st.warning("Please fill all fields")