# ------------------------------ PROGRESS -----------------------------
elif page == "My Progress":
    section_heading("YOUR LEARNING JOURNEY","My Progress","A simple snapshot of the work you've saved in this app.")
    total_notes = conn.execute("SELECT COUNT(*) FROM notes WHERE username=?",(username,)).fetchone()[0]
    total_tasks = conn.execute("SELECT COUNT(*) FROM tasks WHERE username=?",(username,)).fetchone()[0]
    complete = conn.execute("SELECT COUNT(*) FROM tasks WHERE username=? AND done=1",(username,)).fetchone()[0]
    a,b,c = st.columns(3)
    a.metric("Notes saved",total_notes)
    b.metric("Tasks created",total_tasks)
    c.metric("Tasks completed",complete)
    if total_tasks:
        st.subheader("Planner completion")
        st.progress(complete/total_tasks)
        st.caption(f"{complete} of {total_tasks} tasks completed")
    else:
        st.info("Add tasks in Study Planner to start tracking your progress.")

# ------------------------------ SETTINGS -----------------------------
elif page == "Settings":
    section_heading("MAKE IT YOURS","Settings","Manage your appearance and account session.")
    st.subheader("Appearance")
    choice = st.radio("Choose your theme",["Dark","Light"],horizontal=True,index=0 if DARK else 1)
    if choice != st.session_state.theme:
        st.session_state.theme = choice
        st.rerun()
    st.divider()
    st.subheader("Account")
    st.write(f"**Name:** {st.session_state.full_name}")
    st.write(f"**Username:** @{username}")
    st.caption("Your password is stored as a salted PBKDF2 hash, not as plain text.")
    st.divider()
    st.subheader("AI connection")
    if get_groq_client() is None:
        st.warning("Groq is not connected yet. Add your API key in Streamlit Cloud Secrets to enable AI features.")
    else:
        st.success("Groq API key detected. AI features are ready to use.")
    st.caption(f"Configured model: {MODEL_NAME}")

st.markdown("<div style='text-align:center;color:var(--muted);padding:32px 0 8px;font-size:.8rem'>Made for curious minds · Smart Study AI</div>",unsafe_allow_html=True)
