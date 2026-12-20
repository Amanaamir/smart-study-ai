            if st.button("End session"):
                st.session_state.focus_running = False
                st.rerun()
    with col2:
        card("☕","Take mindful breaks","Stand up, stretch, hydrate and rest your eyes between sessions.")
        st.write("")
        card("✦","Set one clear goal","Decide what “done” looks like before you begin.")

# ------------------------------ VIDEOS --------------------------------
elif page == "Video Recommendations":
    section_heading("LEARN VISUALLY","Video Recommendations","Search YouTube for lessons, explainers and revision videos.")
    topic = st.text_input("What do you want to learn?",placeholder="e.g. quadratic equations, organic chemistry, Python basics")
    kind = st.selectbox("Video type",["Beginner tutorials","Quick revision","Full lectures","Practice problems"])
    if st.button("Find learning videos →",type="primary"):
        if topic.strip():
            query = f"{topic} {kind} educational"
            st.markdown(f"### Results for: {topic}")
            st.link_button("Open YouTube search ↗",youtube_search(query),use_container_width=True)
            st.caption("YouTube search results are live and may vary. Choose a video that matches your syllabus.")
        else:
            st.warning("Enter a topic to search.")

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
