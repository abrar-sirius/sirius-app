import streamlit as st
from groq import Groq
import base64
from pypdf import PdfReader
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import re
import json

st.set_page_config(page_title="سيريوس", page_icon="✨", layout="centered")

f_link = "https:" + "//fonts." + "googleapis" + ".com/css2?family=Tajawal:wght@500;700&display=swap"
st.markdown(f'<link href="{f_link}" rel="stylesheet">', unsafe_allow_html=True)
st.markdown("""
<style>
html, body, [class*="css"], .stApp, button, input, textarea, select, p, label, div {
    font-family: 'Tajawal', sans-serif !important;
    font-weight: 500 !important;
    direction: rtl;
    text-align: right;
}
h1, h2, h3, strong, b { font-weight: 700 !important; }
.stApp { background: linear-gradient(180deg, #E1F2FA 0%, #98D5EE 50%, #4FB3DA 100%); }
.main .block-container {
    background-color: rgba(255, 255, 255, 0.95);
    padding: 2.2rem 2.5rem;
    border-radius: 24px;
    box-shadow: 0 12px 35px rgba(4, 32, 46, 0.18);
    border: 1px solid #98D5EE;
    margin-top: 1.5rem;
    margin-bottom: 2rem;
}
.sirius-hero {
    background: linear-gradient(135deg, #04202E 0%, #0A3C55 45%, #0F5E83 80%, #1786B4 100%);
    color: #ffffff;
    padding: 2rem 1.5rem;
    border-radius: 20px;
    text-align: center;
    margin-bottom: 1.4rem;
    box-shadow: 0 8px 25px rgba(4, 32, 46, 0.3);
    border: 1px solid #4FB3DA;
}
.sirius-hero h1 { color: #ffffff !important; font-size: 2.5rem !important; margin: 0 0 0.6rem 0 !important; }
.sirius-slogan {
    color: #E1F2FA !important;
    font-size: 1.05rem !important;
    margin: 0 0 1rem 0 !important;
    padding: 0.55rem 1.2rem;
    background: rgba(255, 255, 255, 0.09);
    border-radius: 12px;
    display: inline-block;
}
.sirius-credits { color: #98D5EE !important; font-size: 0.92rem !important; margin: 0.4rem 0 0 0 !important; }
.stButton > button {
    background: linear-gradient(135deg, #0A3C55 0%, #1786B4 100%) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 14px !important;
    padding: 0.6rem 1.5rem !important;
    box-shadow: 0 4px 14px rgba(10, 60, 85, 0.25) !important;
}
.stTextInput > div > div > input, .stTextArea textarea, .stSelectbox > div > div {
    border-radius: 12px !important;
    border: 1.5px solid #4FB3DA !important;
    background-color: #F8FCFE !important;
    text-align: right !important;
    direction: rtl !important;
}
</style>
""", unsafe_allow_html=True)

GROQ_API_KEY = st.secrets["GROQ_API_KEY"]

@st.cache_resource
def get_sheets():
    p = "https" + "://"
    g = "googleapis" + ".com/"
    scopes = [p + "www." + g + "auth/spreadsheets", p + "www." + g + "auth/drive"]
    creds_dict = json.loads(st.secrets["GCP_JSON"])
    creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
    gc = gspread.authorize(creds)
    sh = gc.open("Sirius_Database")
    return sh.worksheet("Students"), sh.worksheet("Duties"), sh.worksheet("Teachers")

try:
    students_sheet, duties_sheet, teachers_sheet = get_sheets()
    db_connected = True
except Exception as e:
    db_connected = False
    db_error = str(e)

BASE_PROMPT = (
    "أنت المساعد الذكي لمنصة سيريوس (Sirius)، مهمتك مساعدة الطالب في فهم وحل الواجبات الدراسية التي ينشرها أستاذه بأسلوب تربوي مشجع باللغة العربية الواضحة.\n"
    "- وجّه الطالب خطوة بخطوة ولا تعطِ الحل النهائي جاهزاً قبل أن يحاول الطالب.\n"
    "- اكتب الرموز والوحدات الرياضية بشكل بسيط ومباشر بدون أي أكواد برمجية معقدة.\n"
    "- عندما يكمل الطالب حله أو يطلب التقييم، قدّم له تقييماً واضحاً يتضمن درجته من 10 وملاحظات مختصرة للأستاذ.\n"
)

t_count = len(teachers_sheet.get_all_records()) if db_connected else 0
s_count = len(students_sheet.get_all_records()) if db_connected else 0

st.markdown(f"""
<div class="sirius-hero">
    <h1>✨ سيريوس</h1>
    <div class="sirius-slogan">« مهما كان حلمك بعيداً وأكبر منك، اسعَ من أجله مهما كانت الظروف تعيقك »</div>
    <p class="sirius-credits">ابتكار وبرمجة الطالبة: أبرار عباس &nbsp;|&nbsp; تحت الإشراف العلمي للأستاذ: إيهاب ناظم</p>
    <div style="margin-top: 1rem; display: flex; justify-content: center; gap: 1.2rem; flex-wrap: wrap;">
        <span style="background: rgba(255,255,255,0.12); padding: 0.4rem 1.1rem; border-radius: 12px; color: #E1F2FA; font-size: 0.92rem;">👨‍🏫 الأساتذة المسجلون: <strong>{t_count}</strong></span>
        <span style="background: rgba(255,255,255,0.12); padding: 0.4rem 1.1rem; border-radius: 12px; color: #E1F2FA; font-size: 0.92rem;">🎓 الواجبات المقيّمة: <strong>{s_count}</strong></span>
    </div>
</div>
""", unsafe_allow_html=True)
role = st.radio("👤 اختر صفة الدخول:", ["🎓 بوابة الطالب", "👨‍🏫 بوابة الأستاذ (الواجبات ومتابعة الطلاب)"], horizontal=True)

if "الأستاذ" in role:
    st.subheader("🔐 بوابة الأساتذة والمشرفين")
    if not db_connected:
        st.error(f"⚠️ تعذر الاتصال بقاعدة البيانات: {db_error}")
    else:
        t_mode = st.radio("اختر الإجراء:", ["🔑 تسجيل دخول أستاذ", "➕ إنشاء حساب أستاذ جديد"], horizontal=True)
        if "إنشاء" in t_mode:
            new_t_name = st.text_input("1️⃣ الاسم الكامل للأستاذ:")
            new_t_sub = st.text_input("2️⃣ المادة الدراسية (مثال: الفيزياء):")
            new_t_code = st.text_input("3️⃣ اختر كود صف خاص بطلابك (مثال: PHY-2026):").strip().upper()
            new_t_pass = st.text_input("4️⃣ اختر رمزاً سرياً لدخولك الخاص:", type="password").strip()
            if st.button("🚀 إنشاء حسابي الآن"):
                if new_t_name.strip() and new_t_sub.strip() and new_t_code and new_t_pass:
                    existing = teachers_sheet.get_all_records()
                    if any(str(r.get("كود الأستاذ", "")).strip().upper() == new_t_code for r in existing):
                        st.error("⚠️ هذا الكود مستخدم من قبل أستاذ آخر.")
                    elif any(str(r.get("الرمز السري", "")).strip() == new_t_pass for r in existing) or new_t_pass == "ABRAR2026":
                        st.error("⚠️ هذا الرمز السري مستخدم.")
                    else:
                        teachers_sheet.append_row([new_t_name.strip(), new_t_pass, new_t_code, new_t_sub.strip()])
                        st.balloons()
                        st.success(f"🎉 تم إنشاء حسابك بنجاح يا **{new_t_name}**! كود طلابك هو **`{new_t_code}`**.")
                else:
                    st.warning("⚠️ يرجى ملء جميع الحقول الأربعة.")
        else:
            teacher_pass = st.text_input("أدخل رمزك السري:", type="password")
            all_teachers = teachers_sheet.get_all_records()
            matched_teacher = next((t for t in all_teachers if str(t.get("الرمز السري", "")).strip() == teacher_pass), None)
            if teacher_pass == "ABRAR2026":
                st.success("👑 أهلاً بكِ **أبرار عباس (المديرة العامة للمنصة)**!")
                st.markdown("### 📋 الأساتذة المسجلون:")
                st.dataframe(all_teachers, use_container_width=True)
                st.markdown("### 📊 سجلات واجبات الطلاب:")
                st.dataframe(students_sheet.get_all_records(), use_container_width=True)
            elif matched_teacher:
                teacher_name = matched_teacher.get("اسم الأستاذ", list(matched_teacher.values())[0])
                class_code = str(matched_teacher.get("كود الأستاذ", list(matched_teacher.values())[2])).strip().upper()
                teacher_sub = str(matched_teacher.get("المادة", list(matched_teacher.values())[3])).strip()
                st.success(f"✅ أهلاً بك **{teacher_name}** ({teacher_sub}) | كود صفك: **`{class_code}`**")
                tab1, tab2 = st.tabs(["📝 نشر واجب جديد لطلابي", "📊 سجل درجات طلابي"])
                with tab1:
                    duty_title = st.text_input("عنوان الواجب:")
                    duty_text = st.text_area("نص سؤال الواجب (أو ملاحظاتك حول الصور):")
                    duty_images = st.file_uploader("📸 إرفاق صور الواجب:", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
                    if st.button("🚀 نشر الواجب الآن"):
                        if duty_title.strip() and (duty_text.strip() or duty_images):
                            with st.spinner("جاري نشر الواجب..."):
                                extracted_imgs = ""
                                if duty_images:
                                    client_v = Groq(api_key=GROQ_API_KEY)
                                    for idx, img_f in enumerate(duty_images, 1):
                                        b64 = base64.b64encode(img_f.getvalue()).decode("utf-8")
                                        res = client_v.chat.completions.create(model="qwen/qwen3.8-27b", messages=[{"role": "user", "content": [{"type": "text", "text": "استخرج نص المسألة الموجودة في هذه الصورة بدقة:"}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}]}], temperature=0.2)
                                        extracted_imgs += f"\n\n[صورة الواجب {idx}]:\n" + res.choices[0].message.content
                                full_body = (duty_text.strip() + extracted_imgs).strip()
                                duties_sheet.append_row([teacher_sub, duty_title, full_body, datetime.now().strftime("%Y-%m-%d %H:%M"), class_code])
                                st.balloons()
                                st.success(f"🎉 تم نشر الواجب لطلاب الكود `{class_code}`!")
                        else:
                            st.warning("⚠️ يرجى كتابة عنوان الواجب وإدخال نص أو صورة.")
                with tab2:
                    if st.button("🔄 تحديث البيانات"):
                        st.rerun()
                    my_records = [r for r in students_sheet.get_all_records() if str(r.get("كود الأستاذ", "")).strip().upper() == class_code]
                    if my_records:
                        st.dataframe(my_records, use_container_width=True)
                    else:
                        st.info(f"لا توجد واجبات مسلّمة لكود `{class_code}` بعد.")
            elif teacher_pass != "":
                st.error("❌ الرمز السري غير صحيح!")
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
