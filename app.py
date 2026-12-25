else:
    if "student_name" not in st.session_state:
        st.session_state.student_name = ""
    if "student_code" not in st.session_state:
        st.session_state.student_code = ""

    if not st.session_state.student_name:
        st.info("👋 أهلاً بك في منصة سيريوس! أدخل اسمك الثلاثي وكود أستاذك لعرض واجباتك:")
        name_input = st.text_input("1️⃣ اسمك الثلاثي:")
        code_input = st.text_input("2️⃣ كود أستاذك (مثال: PHY-2026):").strip().upper()
        if st.button("🚀 عرض واجباتي الآن"):
            if name_input.strip() and code_input:
                st.session_state.student_name = name_input.strip()
                st.session_state.student_code = code_input
                st.balloons()
                st.rerun()
            else:
                st.warning("⚠️ يرجى كتابة اسمك الثلاثي وكود أستاذك.")
    else:
        col_name, col_out = st.columns([3, 1])
        with col_name:
            st.success(f"🎓 الطالب: **{st.session_state.student_name}** | 🏷️ كود الصف: **`{st.session_state.student_code}`**")
        with col_out:
            if st.button("تغيير البيانات"):
                st.session_state.student_name = ""
                st.session_state.student_code = ""
                st.session_state.messages = []
                st.rerun()

        if db_connected:
            all_duties = duties_sheet.get_all_records()
            sub_duties = [d for d in all_duties if str(d.get("كود الأستاذ", "")).strip().upper() == st.session_state.student_code]

            if not sub_duties:
                st.info(f"لا توجد واجبات منشورة حالياً لكود الصف **`{st.session_state.student_code}`**.")
            else:
                duty_options = [f"{d['المادة']} - {d['عنوان الواجب']} ({d['التاريخ']})" for d in sub_duties]
                selected_label = st.selectbox("📌 اختر الواجب المطلوب حله:", duty_options)
                selected_duty = sub_duties[duty_options.index(selected_label)]

                st.warning(f"**تفاصيل الواجب المطلوب:**\n\n{selected_duty['نص الواجب']}")

                if st.session_state.get("active_duty") != selected_label:
                    st.session_state.active_duty = selected_label
                    st.session_state.messages = [
                        {"role": "assistant", "content": f"أهلاً بك يا **{st.session_state.student_name}**! أرسل خطوات حلك لهذا الواجب (كتابةً، أو بصورة، أو PDF، أو بصمة صوتية) وسأقوم بتصحيحها وتقييم درجتك للأستاذ!"}
                    ]

                for msg in st.session_state.messages:
                    with st.chat_message(msg["role"]):
                        st.markdown(msg["content"])

                with st.expander("📎 إرفاق صورة الحل، ملف PDF، أو بصمة صوتية 🎙️", expanded=False):
                    col1, col2 = st.columns(2)
                    with col1:
                        uploaded_image = st.file_uploader("📸 صورة الحل:", type=["jpg", "jpeg", "png"])
                    with col2:
                        uploaded_pdf = st.file_uploader("📄 ملف PDF:", type=["pdf"])
                    audio_value = st.audio_input("🎙️ بصمة صوتية:")

                client = Groq(api_key=GROQ_API_KEY)
                voice_text = None
                if audio_value is not None:
                    audio_bytes = audio_value.getvalue()
                    if st.session_state.get("last_audio") != audio_bytes:
                        st.session_state.last_audio = audio_bytes
                        with st.spinner("جاري سماع بصمتك الصوتية..."):
                            transcription = client.audio.transcriptions.create(file=("voice.wav", audio_bytes), model="whisper-large-v3-turbo", language="ar")
                            voice_text = transcription.text

                text_input = st.chat_input("اكتب خطوات حلك هنا، أو اكتب (تقييم) لإرسال درجتك للأستاذ...")
                final_prompt = text_input if text_input else voice_text

                if final_prompt:
                    pdf_context = ""
                    if uploaded_pdf is not None:
                        reader = PdfReader(uploaded_pdf)
                        extracted = "".join([page.extract_text() or "" for page in reader.pages[:5]])
                        if extracted.strip():
                            pdf_context = f"\n\n[محتوى PDF]:\n{extracted[:3000]}\n"

                    display_prompt = f"🎙️ *(بصمة صوتية)*: {final_prompt}" if voice_text else final_prompt
                    st.session_state.messages.append({"role": "user", "content": display_prompt})

                    with st.chat_message("user"):
                        if uploaded_image:
                            st.image(uploaded_image, width=250)
                        if uploaded_pdf:
                            st.info(f"📄 تم إرفاق: {uploaded_pdf.name}")
                        st.markdown(display_prompt)

                    with st.chat_message("assistant"):
                        with st.spinner("سيريوس يراجع حلك..."):
                            sys_prompt = BASE_PROMPT + f"\n[الواجب الحالي: {selected_duty['عنوان الواجب']} | نصه: {selected_duty['نص الواجب']} | الطالب: {st.session_state.student_name}]."
                            full_query = final_prompt + pdf_context
                            if uploaded_image is not None:
                                b64_img = base64.b64encode(uploaded_image.getvalue()).decode("utf-8")
                                msgs = [{"role": "user", "content": [{"type": "text", "text": sys_prompt + "\n\nإجابة الطالب: " + full_query}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}]}]
                                completion = client.chat.completions.create(model="qwen/qwen3.8-27b", messages=msgs, temperature=0.3)
                            else:
                                msgs = [{"role": "system", "content": sys_prompt}] + [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]] + [{"role": "user", "content": full_query}]
                                completion = client.chat.completions.create(model="openai/gpt-oss-120b", messages=msgs, temperature=0.3)

                            reply = completion.choices[0].message.content
                            st.markdown(reply)

                            score_match = re.search(r"(\d+)\s*/\s*10|(\d+)\s*من\s*10", reply)
                            score_val = score_match.group(1) or score_match.group(2) if score_match else None

                            if score_val == "10":
                                st.snow()
                                st.success("🌟 ممتاز! درجة كاملة 10/10!")

                            if score_val or any(k in final_prompt for k in ["تقييم", "تقرير"]):
                                try:
                                    final_score = f"{score_val}/10" if score_val else "مكتمل"
                                    clean_note = reply[:120].replace("\n", " ") + "..."
                                    students_sheet.append_row([st.session_state.student_name, selected_duty["المادة"], selected_duty["عنوان الواجب"], final_score, clean_note, datetime.now().strftime("%Y-%m-%d %H:%M"), st.session_state.student_code])
                                    st.toast("✅ تم إرسال تقييمك ودرجتك إلى سجل أستاذك!")
                                except Exception:
                                    pass

                    st.session_state.messages.append({"role": "assistant", "content": reply})
else:
    if "student_name" not in st.session_state:
        st.session_state.student_name = ""
    if "student_code" not in st.session_state:
        st.session_state.student_code = ""

    if not st.session_state.student_name:
        st.info("👋 أهلاً بك في منصة سيريوس! أدخل اسمك الثلاثي وكود أستاذك لعرض واجباتك:")
        name_input = st.text_input("1️⃣ اسمك الثلاثي:")
        code_input = st.text_input("2️⃣ كود أستاذك (مثال: PHY-2026):").strip().upper()
        if st.button("🚀 عرض واجباتي الآن"):
            if name_input.strip() and code_input:
                st.session_state.student_name = name_input.strip()
                st.session_state.student_code = code_input
                st.balloons()
                st.rerun()
            else:
                st.warning("⚠️ يرجى كتابة اسمك الثلاثي وكود أستاذك.")
    else:
        col_name, col_out = st.columns([3, 1])
        with col_name:
            st.success(f"🎓 الطالب: **{st.session_state.student_name}** | 🏷️ كود الصف: **`{st.session_state.student_code}`**")
        with col_out:
            if st.button("تغيير البيانات"):
                st.session_state.student_name = ""
                st.session_state.student_code = ""
                st.session_state.messages = []
                st.rerun()

        if db_connected:
            all_duties = duties_sheet.get_all_records()
            sub_duties = [d for d in all_duties if str(d.get("كود الأستاذ", "")).strip().upper() == st.session_state.student_code]

            if not sub_duties:
                st.info(f"لا توجد واجبات منشورة حالياً لكود الصف **`{st.session_state.student_code}`**.")
            else:
                duty_options = [f"{d['المادة']} - {d['عنوان الواجب']} ({d['التاريخ']})" for d in sub_duties]
                selected_label = st.selectbox("📌 اختر الواجب المطلوب حله:", duty_options)
                selected_duty = sub_duties[duty_options.index(selected_label)]

                st.warning(f"**تفاصيل الواجب المطلوب:**\n\n{selected_duty['نص الواجب']}")

                if st.session_state.get("active_duty") != selected_label:
                    st.session_state.active_duty = selected_label
                    st.session_state.messages = [
                        {"role": "assistant", "content": f"أهلاً بك يا **{st.session_state.student_name}**! أرسل خطوات حلك لهذا الواجب (كتابةً، أو بصورة، أو PDF، أو بصمة صوتية) وسأقوم بتصحيحها وتقييم درجتك للأستاذ!"}
                    ]

                for msg in st.session_state.messages:
                    with st.chat_message(msg["role"]):
                        st.markdown(msg["content"])

                with st.expander("📎 إرفاق صورة الحل، ملف PDF، أو بصمة صوتية 🎙️", expanded=False):
                    col1, col2 = st.columns(2)
                    with col1:
                        uploaded_image = st.file_uploader("📸 صورة الحل:", type=["jpg", "jpeg", "png"])
                    with col2:
                        uploaded_pdf = st.file_uploader("📄 ملف PDF:", type=["pdf"])
                    audio_value = st.audio_input("🎙️ بصمة صوتية:")

                client = Groq(api_key=GROQ_API_KEY)
                voice_text = None
                if audio_value is not None:
                    audio_bytes = audio_value.getvalue()
                    if st.session_state.get("last_audio") != audio_bytes:
                        st.session_state.last_audio = audio_bytes
                        with st.spinner("جاري سماع بصمتك الصوتية..."):
                            transcription = client.audio.transcriptions.create(file=("voice.wav", audio_bytes), model="whisper-large-v3-turbo", language="ar")
                            voice_text = transcription.text

                text_input = st.chat_input("اكتب خطوات حلك هنا، أو اكتب (تقييم) لإرسال درجتك للأستاذ...")
                final_prompt = text_input if text_input else voice_text

                if final_prompt:
                    pdf_context = ""
                    if uploaded_pdf is not None:
                        reader = PdfReader(uploaded_pdf)
                        extracted = "".join([page.extract_text() or "" for page in reader.pages[:5]])
                        if extracted.strip():
                            pdf_context = f"\n\n[محتوى PDF]:\n{extracted[:3000]}\n"

                    display_prompt = f"🎙️ *(بصمة صوتية)*: {final_prompt}" if voice_text else final_prompt
                    st.session_state.messages.append({"role": "user", "content": display_prompt})

                    with st.chat_message("user"):
                        if uploaded_image:
                            st.image(uploaded_image, width=250)
                        if uploaded_pdf:
                            st.info(f"📄 تم إرفاق: {uploaded_pdf.name}")
                        st.markdown(display_prompt)

                    with st.chat_message("assistant"):
                        with st.spinner("سيريوس يراجع حلك..."):
                            sys_prompt = BASE_PROMPT + f"\n[الواجب الحالي: {selected_duty['عنوان الواجب']} | نصه: {selected_duty['نص الواجب']} | الطالب: {st.session_state.student_name}]."
                            full_query = final_prompt + pdf_context
                            if uploaded_image is not None:
                                b64_img = base64.b64encode(uploaded_image.getvalue()).decode("utf-8")
                                msgs = [{"role": "user", "content": [{"type": "text", "text": sys_prompt + "\n\nإجابة الطالب: " + full_query}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}]}]
                                completion = client.chat.completions.create(model="qwen/qwen3.8-27b", messages=msgs, temperature=0.3)
                            else:
                                msgs = [{"role": "system", "content": sys_prompt}] + [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]] + [{"role": "user", "content": full_query}]
                                completion = client.chat.completions.create(model="openai/gpt-oss-120b", messages=msgs, temperature=0.3)

                            reply = completion.choices[0].message.content
                            st.markdown(reply)

                            score_match = re.search(r"(\d+)\s*/\s*10|(\d+)\s*من\s*10", reply)
                            score_val = score_match.group(1) or score_match.group(2) if score_match else None

                            if score_val == "10":
                                st.snow()
                                st.success("🌟 ممتاز! درجة كاملة 10/10!")

                            if score_val or any(k in final_prompt for k in ["تقييم", "تقرير"]):
                                try:
                                    final_score = f"{score_val}/10" if score_val else "مكتمل"
                                    clean_note = reply[:120].replace("\n", " ") + "..."
                                    students_sheet.append_row([st.session_state.student_name, selected_duty["المادة"], selected_duty["عنوان الواجب"], final_score, clean_note, datetime.now().strftime("%Y-%m-%d %H:%M"), st.session_state.student_code])
                                    st.toast("✅ تم إرسال تقييمك ودرجتك إلى سجل أستاذك!")
                                except Exception:
                                    pass

                    st.session_state.messages.append({"role": "assistant", "content": reply})
