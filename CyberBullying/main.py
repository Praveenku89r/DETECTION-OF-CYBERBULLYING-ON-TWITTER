# Twitter Cyberbullying Detection using Machine Learning (Streamlit)

import streamlit as st
import pandas as pd
import pickle
import sqlite3
import hashlib
import datetime
import html
from stop_words import get_stop_words

# ================= DATABASE =================
conn = sqlite3.connect("database.db", check_same_thread=False)
c = conn.cursor()

def create_tables():
    c.execute("""CREATE TABLE IF NOT EXISTS users (
                    username TEXT,
                    password TEXT,
                    blocked INTEGER DEFAULT 0
                )""")
    c.execute("""CREATE TABLE IF NOT EXISTS tweets (
                    username TEXT,
                    tweet TEXT,
                    result TEXT,
                    date TEXT
                )""")
    conn.commit()

create_tables()

# ================= SAFE DATAFRAME FIX =================
def safe_dataframe(df):
    df = df.copy()
    df = df.fillna("")
    for col in df.columns:
        df[col] = df[col].astype(str)
    return df

# ================= SECURITY =================
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password, hashed):
    return hash_password(password) == hashed

# ================= LOAD MODEL =================
model = pickle.load(open("finalized_model.sav", "rb"))
vectorizer = pickle.load(open("cv.pkl", "rb"))

stop_words = set(get_stop_words("english"))


def predict_tweet(text):
    text = text.lower()
    for ch in ["@", "#", "rt", ":", ",", ".", "!", "?"]:
        text = text.replace(ch, " ")
    words = [w for w in text.split() if w not in stop_words]
    clean_text = " ".join(words)
    vect = vectorizer.transform([clean_text])
    return model.predict(vect)[0]

# ================= UI =================
st.set_page_config(page_title="Twitter Cyberbullying Detection", layout="wide")
st.title("Twitter Cyberbullying Detection")

params = st.query_params
menu = ["SignUp", "Login", "AdminPage"]
menu_param = params.get('menu', [None])[0]
if menu_param in menu:
    choice = st.sidebar.selectbox("Menu", menu, index=menu.index(menu_param))
else:
    choice = st.sidebar.selectbox("Menu", menu)

# ================= SIGN UP =================
if choice == "SignUp":
    st.subheader("Create New Account")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Signup"):
        hashed = hash_password(password)
        c.execute("INSERT INTO users VALUES (?,?,?)", (username, hashed, 0))
        conn.commit()
        st.success("You have successfully created a valid Account")
        st.info("Go to Login Menu to login")

# ================= LOGIN =================
elif choice == "Login":
    st.subheader("Login Section")

    username = st.sidebar.text_input("User Name")
    password = st.sidebar.text_input("Password", type="password")

    if st.sidebar.checkbox("Login"):
        c.execute("SELECT * FROM users WHERE username=?", (username,))
        data = c.fetchone()

        if data and verify_password(password, data[1]):
            if len(data) > 2 and data[2] == 1:
                st.error("Your account has been blocked. Contact admin.")
            else:
                st.success(f"Logged In as {username}")

                tweet = st.text_area("Tweet")

                if st.button("Submit"):
                    prediction = predict_tweet(tweet)
                    result = "Cyberbullying" if prediction == 1 else "Non-Cyberbullying"
                    date = datetime.datetime.now()

                    c.execute(
                        "INSERT INTO tweets VALUES (?,?,?,?)",
                        (username, tweet, result, date)
                    )
                    conn.commit()
                    st.success("Tweeted Successfully")

                st.subheader("Most Recent Tweet")
                df = pd.read_sql(
                    "SELECT username AS User, tweet AS Tweet, date AS Date "
                    "FROM tweets ORDER BY date DESC LIMIT 1",
                    conn
                )
                df = safe_dataframe(df)
                for col in df.columns:
                    df[col] = df[col].astype(str)
                # Show the most recent tweet in table format
                st.dataframe(df) 
        else:
            st.warning("Incorrect Username/Password")

# ================= ADMIN PAGE =================
elif choice == "AdminPage":
    st.subheader("Admin Page")
    admin_user = st.sidebar.text_input("User Name")
    admin_pass = st.sidebar.text_input("Password", type="password")

    if st.sidebar.button("Login"):
        if admin_user == "admin" and admin_pass == "admin":
            st.session_state.admin = True
            st.success("Logged In as admin")
        else:
            st.error("Invalid Admin Credentials")

    if st.session_state.get("admin", False):
        task_param = st.query_params.get('task', [None])[0]
        task_options = ["View Tweets", "View Users"]
        if task_param in task_options:
            task = st.selectbox("Task", task_options, index=task_options.index(task_param))
        else:
            task = st.selectbox("Task", task_options)

        if task == "View Tweets":
            st.subheader("View Tweets")
            df = pd.read_sql(
                "SELECT rowid, username AS User, tweet AS Tweet, "
                "result AS Result, date AS Date FROM tweets",
                conn
            )
            df = safe_dataframe(df)

            # Build a styled, striped HTML table with hover effects and an inline JS dropdown menu
            table_html = """
            <style>
            .cv-table { width:100%; border-collapse:collapse; font-family: Arial, sans-serif; }
            .cv-table th { border:1px solid #ddd; padding:8px; text-align:left; background:#fff; font-weight:bold }
            .cv-table td { border:1px solid #ddd; padding:8px; vertical-align:top; }
            .cv-table tr:nth-child(even) { background:#fbfbfb }
            .cv-table tr:hover { background:#f1f1f1 }
            </style>
            <table class='cv-table'>
              <thead>
                <tr>
                  <th>User</th>
                  <th>Tweet</th>
                  <th>Result</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
            """
            for i, row in df.iterrows():
                rowid = row.get('rowid', i)
                user = html.escape(row['User'])
                tweet_text = html.escape(row['Tweet'])
                date_text = html.escape(row['Date'])
                res_text = html.escape(row['Result'])
                color = 'red' if str(res_text).lower().startswith('cyber') else 'green'
                menu_html = ""
                table_html += (
                    f"<tr>"
                    f"<td><a href='?action=confirm_block&row={rowid}&menu=AdminPage' title='Block user' style='color:inherit;text-decoration:none'>{user}</a></td>"
                    f"<td style='white-space:pre-wrap'><a href='?action=confirm_remove&row={rowid}&menu=AdminPage' title='Remove tweet' style='color:inherit;text-decoration:none'>{tweet_text}</a></td>"
                    f"<td><span style='color:{color}; font-weight:bold'>{res_text}</span></td>"
                    f"<td>{date_text}</td>"
                    f"</tr>"
                )
            table_html += "</tbody></table>"

            # JavaScript to toggle dropdown visibility and close when clicking outside
            js = ""

            st.components.v1.html(table_html + js, height=min(500, 60*len(df)+100), scrolling=True)

            # Handle actions triggered via query params (links inside dropdown)
            params = st.query_params
            action = params.get('action', [None])[0]
            row_param = params.get('row', [None])[0]
            if action and row_param:
                try:
                    selected_rowid = int(row_param)
                except Exception:
                    selected_rowid = None

                if selected_rowid is not None:
                    # Find the selected row details
                    sel = df[df['rowid'] == str(selected_rowid)]
                    if sel.empty:
                        st.error('Row not found.')
                        st.set_query_params(menu='AdminPage', task='View Tweets')
                        st.experimental_rerun()

                    username = sel.iloc[0]['User']
                    tweet_text = sel.iloc[0]['Tweet']

                    # Confirmation modals for user interactions
                    if action == 'confirm_remove':
                        with st.modal('Confirm Remove Tweet'):
                            st.write('Are you sure you want to remove this tweet?')
                            st.write(f"**{tweet_text}**")
                            col1, col2 = st.columns([1,1])
                            if col1.button('Remove Tweet'):
                                c.execute("DELETE FROM tweets WHERE rowid=?", (selected_rowid,))
                                conn.commit()
                                st.success('Tweet removed.')
                                st.set_query_params(menu='AdminPage', task='View Tweets')
                                st.experimental_rerun()
                            if col2.button('Cancel'):
                                st.set_query_params(menu='AdminPage', task='View Tweets')
                                st.experimental_rerun()

                    elif action == 'confirm_block':
                        with st.modal('Confirm Block User'):
                            st.write(f"Are you sure you want to block user **{username}**?")
                            col1, col2 = st.columns([1,1])
                            if col1.button('Block User'):
                                c.execute("UPDATE users SET blocked=1 WHERE username=?", (username,))
                                conn.commit()
                                st.success(f'User {username} blocked.')
                                st.set_query_params(menu='AdminPage', task='View Tweets')
                                st.experimental_rerun()
                            if col2.button('Cancel'):
                                st.set_query_params(menu='AdminPage', task='View Tweets')
                                st.experimental_rerun()

                    # Keep immediate actions as fallback
                    elif action == 'remove':
                        c.execute("DELETE FROM tweets WHERE rowid=?", (selected_rowid,))
                        conn.commit()
                        st.success('Tweet removed.')
                        st.set_query_params(menu='AdminPage', task='View Tweets')
                        st.experimental_rerun()
                    elif action == 'block':
                        c.execute("UPDATE users SET blocked=1 WHERE username=?", (username,))
                        conn.commit()
                        st.success(f'User {username} blocked.')
                        st.set_query_params(menu='AdminPage', task='View Tweets')
                        st.experimental_rerun()
            st.markdown('---')



        elif task == "View Users":
            st.subheader("View Users")
            df = pd.read_sql(
                "SELECT username AS User, blocked AS Blocked FROM users",
                conn
            )
            df = safe_dataframe(df)
            for col in df.columns:
                df[col] = df[col].astype(str)
            # Display users in a table
            st.dataframe(df)


