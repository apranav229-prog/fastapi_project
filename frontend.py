import streamlit as st
import requests
import base64
import urllib.parse

BASE_URL = "http://localhost:8080"

st.set_page_config(page_title="Social Feed App", page_icon="📸", layout="centered")

# --- SESSION STATE INITIALIZATION ---
if "token" not in st.session_state:
    st.session_state.token = None
if "user_email" not in st.session_state:
    st.session_state.user_email = None


# --- HELPER API FUNCTIONS ---
def login_user(email, password):
    try:
        response = requests.post(
            f"{BASE_URL}/auth/jwt/login",
            data={"username": email, "password": password}
        )
        if response.status_code == 200:
            token_data = response.json()
            st.session_state.token = token_data["access_token"]
            st.session_state.user_email = email
            st.success("Welcome back! Authentication verified.")
            st.rerun()
        else:
            st.error(f"Login rejection notice: {response.json().get('detail', 'Invalid access credentials.')}")
    except Exception as e:
        st.error(f"Failed to reach server node: {str(e)}")


def register_user(email, password):
    try:
        # FIXED: Enforced explicit router endpoint targets matching fastapi_users layout rules
        response = requests.post(
            f"{BASE_URL}/auth/register",
            json={"email": email, "password": password}
        )
        if response.status_code == 201:
            st.success("Registration completed successfully! Proceed to sign-in panel.")
        else:
            st.error(f"Registration rejected: {response.json().get('detail', 'Invalid target entry.')}")
    except Exception as e:
        st.error(f"Failed to reach server node: {str(e)}")


# Optimization Performance Adjustment: Client-side network cache interface
@st.cache_data(ttl=15, show_spinner=False)
def fetch_feed(token):
    headers = {"Authorization": f"Bearer {token}"}
    try:
        response = requests.get(f"{BASE_URL}/feed", headers=headers)
        if response.status_code == 200:
            return response.json().get("posts", [])
    except Exception:
        pass
    return []


def upload_post(file, caption):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    files = {"file": (file.name, file.getvalue(), file.type)}
    data = {"caption": caption}
    try:
        response = requests.post(f"{BASE_URL}/upload", headers=headers, files=files, data=data)
        if response.status_code == 200:
            st.success("Post successfully published to network!")
            st.cache_data.clear()  # Purge cache entries so timeline additions update instantly
            return True
        else:
            st.error(f"Upload operation aborted: {response.json().get('detail', 'Unknown runtime exception.')}")
    except Exception as e:
        st.error(f"Upload operation failure: {str(e)}")
    return False


def delete_post(post_id):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    try:
        response = requests.delete(f"{BASE_URL}/posts/{post_id}", headers=headers)
        if response.status_code == 200:
            st.toast("Post successfully removed.")
            st.cache_data.clear()  # Invalidate tracking cache mapping to force fresh sync
            st.rerun()
        else:
            st.error(f"Deletion execution failure: {response.json().get('detail')}")
    except Exception as e:
        st.error(f"System processing exception: {str(e)}")


# --- UI INTERFACE ENGINE LAYOUT ---

if st.session_state.token:
    st.sidebar.title("👤 Session Identity")
    st.sidebar.write(f"Active Account:  \n`{st.session_state.user_email}`")
    if st.sidebar.button("Terminate Session", use_container_width=True):
        st.session_state.token = None
        st.session_state.user_email = None
        st.cache_data.clear()
        st.rerun()

if not st.session_state.token:
    st.title("📸 Welcome to SocialApp")
    tab1, tab2 = st.tabs(["🔒 Account Login", "📝 New Registration"])
    
    with tab1:
        st.subheader("Login to your account")
        login_email = st.text_input("Email Address", key="login_email")
        login_password = st.text_input("Password Secure Entry", type="password", key="login_password")
        if st.button("Log In", use_container_width=True):
            if login_email and login_password:
                login_user(login_email, login_password)
            else:
                st.warning("All verification input modules require complete content entry.")
                
    with tab2:
        st.subheader("Create a new account")
        reg_email = st.text_input("Email Address Address", key="reg_email")
        reg_password = st.text_input("Password Setup Entry", type="password", key="reg_password")
        if st.button("Register Account", use_container_width=True):
            if reg_email and reg_password:
                register_user(reg_email, reg_password)
            else:
                st.warning("All registration fields must be completed.")

else:
    st.title("📱 Social App Dashboard")
    app_tab1, app_tab2 = st.tabs(["🏠 Global Timeline Feed", "📤 Share Media Update"])
    
    with app_tab1:
        st.subheader("Recent Activity Stream")
        posts = fetch_feed(st.session_state.token)
        
        if not posts:
            st.info("The feed is currently empty. Be the first to upload something!")
            
        for post in posts:
            with st.container(border=True):
                col1, col2 = st.columns([0.85, 0.15])
                with col1:
                    st.markdown(f"👤 **{post['email']}**")
                    if post.get('created_at'):
                        st.caption(f"Timeline Sync: {post['created_at'][:16].replace('T', ' ')}")
                with col2:
                    if post.get("is_owner"):
                        if st.button("🗑️", key=f"del_{post['id']}", help="Remove this element from global stream"):
                            delete_post(post["id"])
                
                if post["url"]:
                    if post.get("file_type") == "video":
                        st.video(post["url"])
                    else:
                        st.image(post["url"], use_container_width=True)
                else:
                    st.warning("⚠️ Target cloud media payload address unavailable.")
                
                if post["caption"]:
                    st.write(post["caption"])
                st.write("") 

    with app_tab2:
        # FIXED: Modified placeholder headline phrasing for better user-facing presentation context
        st.subheader("Share something new with your network!")
        uploaded_file = st.file_uploader("Select asset package payload", type=["jpg", "jpeg", "png", "mp4", "mov"])
        caption_text = st.text_area("Write a caption...", max_chars=280)
        
        if st.button("Publish Post", use_container_width=True):
            if uploaded_file:
                with st.spinner("Streaming assets to remote backend engine endpoints..."):
                    success = upload_post(uploaded_file, caption_text)
                    if success:
                        st.rerun()
            else:
                st.error("Operation validation exception: Missing file attachment payload.")