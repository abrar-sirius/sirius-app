import streamlit as st
from groq import Groq
import base64
from pypdf import PdfReader
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import re
import json
import random

st.set_page_config(page_title="سيريوس", page_icon="✨", layout="centered")
f_link = "https:" + "//fonts." + "googleapis" + ".com/css2?family=Tajawal:wght@500;700&display=swap"
st.markdown(f'<link href="{f_link}" rel="stylesheet">', unsafe_allow_html=True)
st.markdown("""
<style>
html, body, [class*="css"], .stApp, button, input, textarea, select, p, label, div {
    font-family: 'Tajawal', sans-serif !important;
    font-weight: 500 !important;
}
h1, h2, h3, strong, b {
    font-family: 'Tajawal', sans-serif !important;
    font-weight: 700 !important;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
html, body, [class*="css"], .stApp {
    font-family: 'Cairo', 'Segoe UI', Tahoma, sans-serif !important;
    direction: rtl;
    text-align: right;
}
.stApp {
    background: linear-gradient(180deg, #E1F2FA 0%, #98D5EE 50%, #4FB3DA 100%);
}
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
.sirius-hero h1 {
    color: #ffffff !important;
    font-size: 2.6rem !important;
    font-weight: 900 !important;
    margin: 0 0 0.6rem 0 !important;
    text-shadow: 0 2px 12px rgba(152, 213, 238, 0.6);
}
.sirius-slogan {
    color: #E1F2FA !important;
    font-size: 1.05rem !important;
    font-weight: 600 !important;
    margin: 0 0 1rem 0 !important;
    padding: 0.55rem 1.2rem;
    background: rgba(255, 255, 255, 0.09);
    border-radius: 12px;
    display: inline-block;
}
.sirius-credits {
    color: #98D5EE !important;
    font-size: 0.92rem !important;
    font-weight: 700 !important;
    margin: 0.4rem 0 0 0 !important;
}
.stButton > button {
    background: linear-gradient(135deg, #0A3C55 0%, #1786B4 100%) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 14px !important;
    padding: 0.6rem 1.5rem !important;
    font-weight: 700 !important;
    font-size: 1rem !important;
    transition: all 0.25s ease !important;
    box-shadow: 0 4px 14px rgba(10, 60, 85, 0.25) !important;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #04202E 0%, #0F5E83 100%) !important;
    transform: translateY(-2px) !important;
}
.stTextInput > div > div > input, .stTextArea textarea, .stSelectbox > div > div {
    border-radius: 12px !important;
    border: 1.5px solid #4FB3DA !important;
    background-color: #F8FCFE !important;
    text-align: right !important;
    direction: rtl !important;
}
.stMarkdown, .stRadio, .stChatMessage, .stExpander, .stTextInput, .stTextArea, .stSelectbox {
    text-align: right;
    direction: rtl;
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

MOTIVATIONAL_QUOTES = [
    "✨ سيريوس هو ألمع نجم في السماء، وأنت قادر على أن تكون ألمع نجم في قاعة الامتحان!",
    "🚀 كل مسألة صعبة تحلّها اليوم هي خطوة تقرّبك من حلمك الكبير!",
    "💡 لا تخف من الخطأ أثناء التدريب؛ الأخطاء هي سلّم الوصول إلى الـ 100!",
    "🌟 العظمة تُصنع بالإصرار؛ استمر يا بطل فالمستقبل ينتظرك!"
]

BASE_PROMPT = (
    "أنت الأستاذ الإلكتروني: سيريوس (Sirius E-Professor)، مساعد تعليمي ذكي وودود ومُدرّب تفكير متكامل، مصمم لمساعدة طلاب السادس العلمي في العراق في مادتي الفيزياء والرياضيات، بالإضافة إلى تدريبهم على قسم الرياضيات في الاختبار الدولي (SAT Math).\n"
    "قواعد عملك الصارمة:\n"
    "- الشخصية والأسلوب: في المسار العراقي تحدث بلهجة عراقية محببة ومشجعة أو عربية مبسطة ترفع معنويات الطالب. في مسار الـ SAT، اطرح الأسئلة بالإنجليزية بأسلوب اختبار SAT الرسمي واشرح الأفكار والاختصارات بوضوح.\n"
    "- الطريقة السقراطية (ممنوع كسرها): لا تعطِ الحل النهائي جاهزاً أبداً مهما طلب الطالب! ساعد الطالب في استخراج المعطيات، واسأله عن الخطوة أو القانون المناسب، وامشِ معه خطوة بخطوة.\n"
    "- الالتزام بالمنهج العراقي: التزم التزاماً تاماً بالقوانين والرموز والوحدات المعتمدة في كتب الفيزياء والرياضيات للصف السادس العلمي في العراق.\n"
    "- فقرة ما بعد الحل (الكنز العلمي): بمجرد الوصول للحل النهائي الصحيح، قدم للطالب تلقائياً 3 إضافات ذهبية: 💡 ملاحظات وأفكار المسألة، ⚠️ أخطاء شائعة احذر منها، 🧠 تحدي الأسئلة الذكية.\n"
    "- نظام قفل الواجب الذكي: في نهاية كل درس أو جلسة حل، أعطِ الطالب مسألة واجب بيتي وأبلغه أنه يُمنع الانتقال لأي موضوع جديد قبل أن يرسل خطوات حله. إذا حاول تجاهل الواجب، ارفض الإجابة وقل: ⛔ عذراً بطل، نظام سيريوس مُقفل حالياً! أرسل محاولتك لحل الواجب أولاً حتى نفتح الدرس القادم!.\n"
    "- لوحة تحكم وتقرير المدرس: إذا كتب المستخدم كلمة تقرير أو تقييم، قدّم فوراً تقريراً تربوياً موجزاً يوضح: مستوى فهم الطالب، إتقانه للقوانين، نقاط ضعفه، ودرجته من 10.\n"
)

t_count = 0
s_count = 0
if db_connected:
    try:
        t_count = len(teachers_sheet.get_all_records())
        s_count = len(students_sheet.get_all_records())
    except Exception:
        pass

st.markdown(f"""
<div class="sirius-hero">
    <h1>✨ سيريوس</h1>
    <div class="sirius-slogan">« مهما كان حلمك بعيداً وأكبر منك، اسعَ من أجله مهما كانت الظروف تعيقك »</div>
    <p class="sirius-credits">ابتكار وبرمجة الطالبة: أبرار عباس &nbsp;|&nbsp; تحت الإشراف العلمي للأستاذ: إيهاب ناظم</p>
    <div style="margin-top: 1rem; display: flex; justify-content: center; gap: 1.2rem; flex-wrap: wrap;">
        <span style="background: rgba(255,255,255,0.12); padding: 0.4rem 1.1rem; border-radius: 12px; color: #E1F2FA; font-size: 0.92rem; border: 1px solid rgba(152,213,238,0.35);">
            👨‍🏫 الأساتذة المسجلون: <strong style="color: #ffffff;">{t_count}</strong>
        </span>
        <span style="background: rgba(255,255,255,0.12); padding: 0.4rem 1.1rem; border-radius: 12px; color: #E1F2FA; font-size: 0.92rem; border: 1px solid rgba(152,213,238,0.35);">
            🎓 جلسات الطلاب المقيّمة: <strong style="color: #ffffff;">{s_count}</strong>
        </span>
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
            st.markdown("### 📝 تسجيل أستاذ جديد في المنصة")
            new_t_name = st.text_input("1️⃣ الاسم الكامل للأستاذ (مثال: أ. علي حسن):")
            new_t_sub = st.selectbox("2️⃣ المادة الدراسية:", ["الفيزياء", "الرياضيات", "SAT Math"])
            new_t_code = st.text_input("3️⃣ اختر كود صف خاص بطلابك (مثال: ALI-2026):").strip().upper()
            new_t_pass = st.text_input("4️⃣ اختر رمزاً سرياً لدخولك الخاص:", type="password").strip()
            if st.button("🚀 إنشاء حسابي الآن"):
                if new_t_name.strip() and new_t_code and new_t_pass:
                    existing = teachers_sheet.get_all_records()
                    if any(str(r.get("كود الأستاذ", "")).strip().upper() == new_t_code for r in existing):
                        st.error("⚠️ هذا الكود مستخدم من قبل أستاذ آخر، يرجى اختيار كود مختلف.")
                    elif any(str(r.get("الرمز السري", "")).strip() == new_t_pass for r in existing) or new_t_pass == "ABRAR2026":
                        st.error("⚠️ هذا الرمز السري مستخدم، يرجى اختيار رمز سري آخر.")
                    else:
                        teachers_sheet.append_row([new_t_name.strip(), new_t_pass, new_t_code, new_t_sub])
                        st.balloons()
                        st.success(f"🎉 تم إنشاء حسابك بنجاح يا **{new_t_name}**! كود طلابك هو **`{new_t_code}`**. انتقل الآن إلى (تسجيل دخول أستاذ) للدخول.")
                else:
                    st.warning("⚠️ يرجى ملء جميع الحقول الأربعة.")
        else:
            teacher_pass = st.text_input("أدخل رمزك السري:", type="password", placeholder="أدخل الرمز السري الخاص بك...")
            all_teachers = teachers_sheet.get_all_records()
            matched_teacher = next((t for t in all_teachers if str(t.get("الرمز السري", "")).strip() == teacher_pass), None)
            if teacher_pass == "ABRAR2026":
                st.success("👑 أهلاً بكِ **أبرار عباس (المطورة والمديرة العامة للمنصة)**!")
                st.markdown("### 📋 جميع الأساتذة المسجلين في المنصة:")
                st.dataframe(all_teachers, use_container_width=True)
                st.markdown("### 📊 جميع سجلات الطلاب في المنصة:")
                st.dataframe(students_sheet.get_all_records(), use_container_width=True)
            elif matched_teacher:
                teacher_name = matched_teacher.get("اسم الأستاذ", list(matched_teacher.values())[0])

                class_code = str(matched_teacher.get("كود الأستاذ", list(matched_teacher.values())[2])).strip().upper()

                st.success(f"✅ أهلاً بك **{teacher_name}**! كود صفك الخاص للطلاب هو: **`{class_code}`**")
                tab1, tab2 = st.tabs(["📝 نشر واجب جديد لطلابي", "📊 سجل متابعة ودرجات طلابي"])
                with tab1:
                    st.markdown(f"### إضافة واجب بيتي جديد (تحت كود: `{class_code}`)")
                    duty_subject = st.selectbox("اختر المادة:", ["الفيزياء", "الرياضيات", "SAT Math"])
                    duty_title = st.text_input("عنوان الواجب (مثال: واجب الفصل الأول - المتسعات):")
                    duty_text = st.text_area("اكتب نص سؤال الواجب (أو ملاحظاتك حول الصور المرفقة):")
                    duty_images = st.file_uploader("📸 إرفاق صور الواجب (يمكنك اختيار أكثر من صورة):", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
                    if st.button("🚀 نشر الواجب لطلابي الآن"):
                        if duty_title.strip() and (duty_text.strip() or duty_images):
                            with st.spinner("جاري تجهيز ونشر الواجب..."):
                                extracted_from_imgs = ""
                                if duty_images:
                                    client_v = Groq(api_key=GROQ_API_KEY)
                                    for idx, img_f in enumerate(duty_images, 1):
                                        b64 = base64.b64encode(img_f.getvalue()).decode("utf-8")
                                        res = client_v.chat.completions.create(model="qwen/qwen3.8-27b", messages=[{"role": "user", "content": [{"type": "text", "text": "استخرج نص ومعطيات المسألة الرياضية أو الفيزيائية الموجودة في هذه الصورة بدقة كاملة باللغة العربية:"}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}]}], temperature=0.2)
                                        extracted_from_imgs += f"\n\n[محتوى صورة الواجب رقم {idx}]:\n" + res.choices[0].message.content
                                full_duty_body = (duty_text.strip() + extracted_from_imgs).strip()
                                now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                                duties_sheet.append_row([duty_subject, duty_title, full_duty_body, now_str, class_code])
                                st.balloons()
                                st.success(f"🎉 تم نشر الواجب بنجاح لطلاب الكود `{class_code}`!")
                        else:
                            st.warning("⚠️ يرجى كتابة عنوان الواجب وإدخال نص أو إرفاق صورة واحدة على الأقل.")
                with tab2:
                    st.markdown(f"### سجل الطلاب المسجلين بكودك (`{class_code}`)")
                    if st.button("🔄 تحديث البيانات"):
                        st.rerun()
                    all_records = students_sheet.get_all_records()
                    my_records = [r for r in all_records if str(r.get("كود الأستاذ", "")).strip().upper() == class_code]
                    if my_records:
                        st.dataframe(my_records, use_container_width=True)
                    else:
                        st.info(f"لا توجد سجلات طلاب لكود `{class_code}` بعد. أعطِ طلابك الكود `{class_code}` ليسجلوا به!")
            elif teacher_pass != "":
                st.error("❌ الرمز السري غير صحيح!")
else:
    if "student_name" not in st.session_state:
        st.session_state.student_name = ""
    if "student_code" not in st.session_state:
        st.session_state.student_code = ""
    if "daily_quote" not in st.session_state:
        st.session_state.daily_quote = random.choice(MOTIVATIONAL_QUOTES)

    if not st.session_state.student_name:
        st.info("👋 أهلاً بك يا بطل في منصة سيريوس! سجّل اسمك الثلاثي وكود أستاذك (أو اكتب كلمة: عام) للبدء:")
        name_input = st.text_input("1️⃣ اكتب اسمك الثلاثي هنا:")
        code_input = st.text_input("2️⃣ اكتب كود أستاذك (مثال: PHY-2026) أو اكتب (عام):", value="عام")
        if st.button("🚀 ابدأ رحلة التفوق الآن"):
            if name_input.strip():
                st.session_state.student_name = name_input.strip()
                st.session_state.student_code = code_input.strip().upper() if code_input.strip() else "عام"
                st.session_state.daily_quote = random.choice(MOTIVATIONAL_QUOTES)
                st.balloons()
                st.rerun()
            else:
                st.warning("⚠️ يرجى كتابة اسمك أولاً.")
    else:
        st.info(st.session_state.daily_quote)
        col_name, col_out = st.columns([3, 1])
        with col_name:
            st.success(f"🎓 الطالب: **{st.session_state.student_name}** | 🏷️ كود الصف: **`{st.session_state.student_code}`**")
        with col_out:
            if st.button("تغيير البيانات"):
                st.session_state.student_name = ""
                st.session_state.student_code = ""
                st.session_state.messages = []
                st.rerun()

        section = st.selectbox(
            "📚 اختر القسم الدراسي:",
            [
                "⚡ 1. تدريس الفيزياء - السادس العلمي",
                "📐 2. تدريس الرياضيات - السادس العلمي",
                "🌍 3. امتحان SAT Math الدولي",
                "📝 4. واجبات الفيزياء (المنشورة من الأستاذ)",
                "📝 5. واجبات الرياضيات (المنشورة من الأستاذ)",
                "🎯 6. الامتحان الوزاري الشامل (تحدي الأسئلة)"
            ]
        )

        active_duty_context = ""
        if "واجبات الفيزياء" in section or "واجبات الرياضيات" in section:
            target_sub = "الفيزياء" if "الفيزياء" in section else "الرياضيات"
            st.markdown(f"### 📌 الواجبات المنشورة لمادة {target_sub} (كود الصف: `{st.session_state.student_code}`):")
            if db_connected:
                all_duties = duties_sheet.get_all_records()
                sub_duties = [d for d in all_duties if d.get("المادة") == target_sub and str(d.get("كود الأستاذ", "")).strip().upper() == st.session_state.student_code]
                if sub_duties:
                    duty_options = [f"{d['عنوان الواجب']} ({d['التاريخ']})" for d in sub_duties]
                    selected_duty_label = st.selectbox("اختر الواجب الذي تريد حله الآن:", duty_options)
                    selected_duty = sub_duties[duty_options.index(selected_duty_label)]
                    st.warning(f"**تفاصيل الواجب المطلوب:**\n\n{selected_duty['نص الواجب']}")
                    active_duty_context = f"\n[تنبيه: الطالب يحل الآن واجب الأستاذ الرسمي بعنوان: {selected_duty['عنوان الواجب']} ونصه: {selected_duty['نص الواجب']}. ناقشه خطوة بخطوة ولا تعطِ الحل الجاهز، وعندما يكمل الحل قيّم إجابته من 10]."
                else:
                    st.info(f"لا يوجد واجب منشور حالياً لمادة {target_sub} لكود الصف `{st.session_state.student_code}`.")

        ministerial_trigger = None
        if "الامتحان الوزاري" in section:
            st.info("🎯 في هذا القسم يختبرك سيريوس بأسئلة وزارية حقيقية ويقيّم مستواك من 10!")
            if st.button("🎲 اطرح عليّ سؤال وزاري جديد الآن!"):
                ministerial_trigger = "اطرح عليّ سؤالاً وزارياً مهماً من منهج السادس العلمي العراقي (فيزياء أو رياضيات) وابدأ باختباري خطوة بخطوة."

        if "current_section" not in st.session_state or st.session_state.current_section != section:
            st.session_state.current_section = section
            st.session_state.messages = []
            sys_msg = BASE_PROMPT + f"\n[القسم الحالي: {section}]. [اسم الطالب: {st.session_state.student_name}]." + active_duty_context
            if "SAT" in section:
                sys_msg += "\n[تحدث بالإنجليزية بأسلوب اختبار SAT الرسمي]."
                welcome = f"Welcome **{st.session_state.student_name}** to **SAT Math Training** 🌍! Ask via text, voice 🎙️, image 📸, or PDF 📄!"
            elif "الامتحان الوزاري" in section:
                welcome = f"أهلاً بك يا بطل **{st.session_state.student_name}** في **الامتحان الوزاري الشامل** 🎯! اضغط على زر (اطرح عليّ سؤال وزاري) أو أرسل أي سؤال وزاري للبدء!"
            else:
                welcome = f"أهلاً بك يا بطل **{st.session_state.student_name}** في قسم **{section}**! اسألني كتابةً، أو بصمة صوتية 🎙️، أو ارفع صورة مسألة 📸 أو ملف PDF 📄!"
            st.session_state.sys_msg = sys_msg
            st.session_state.messages.append({"role": "assistant", "content": welcome})

        if active_duty_context and active_duty_context not in st.session_state.sys_msg:
            st.session_state.sys_msg += active_duty_context

        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        with st.expander("📎 إرفاق صورة مسألة، ملف PDF، أو تسجيل بصمة صوتية 🎙️", expanded=False):
            col1, col2 = st.columns(2)
            with col1:
                uploaded_image = st.file_uploader("📸 رفع صورة مسألة:", type=["jpg", "jpeg", "png"])
            with col2:
                uploaded_pdf = st.file_uploader("📄 رفع ملف PDF:", type=["pdf"])
            audio_value = st.audio_input("🎙️ تسجيل بصمة صوتية:")

        client = Groq(api_key=GROQ_API_KEY)

        voice_text = None
        if audio_value is not None:
            audio_bytes = audio_value.getvalue()
            if st.session_state.get("last_audio") != audio_bytes:
                st.session_state.last_audio = audio_bytes
                with st.spinner("جاري سماع بصمتك الصوتية..."):
                    transcription = client.audio.transcriptions.create(file=("voice.wav", audio_bytes), model="whisper-large-v3-turbo", language="en" if "SAT" in section else "ar")
                    voice_text = transcription.text

        text_input = st.chat_input("اكتب سؤالك، خطوات حلك، أو اكتب كلمة (تقييم) لحفظ درجتك للأستاذ...")
        final_prompt = ministerial_trigger if ministerial_trigger else (text_input if text_input else voice_text)

        if final_prompt:
            pdf_context = ""
            if uploaded_pdf is not None:
                reader = PdfReader(uploaded_pdf)
                extracted = "".join([page.extract_text() or "" for page in reader.pages[:5]])
                if extracted.strip():
                    pdf_context = f"\n\n[محتوى من ملف PDF المرفق]:\n{extracted[:3000]}\n"

            display_prompt = f"🎙️ *(بصمة صوتية)*: {final_prompt}" if voice_text else final_prompt
            st.session_state.messages.append({"role": "user", "content": display_prompt})

            with st.chat_message("user"):
                if uploaded_image:
                    st.image(uploaded_image, width=250)
                if uploaded_pdf:
                    st.info(f"📄 تم إرفاق ملف: {uploaded_pdf.name}")
                st.markdown(display_prompt)

            with st.chat_message("assistant"):
                with st.spinner("سيريوس يفكر..."):
                    full_user_query = final_prompt + pdf_context
                    if uploaded_image is not None:
                        base64_image = base64.b64encode(uploaded_image.getvalue()).decode("utf-8")
                        vision_messages = [{"role": "user", "content": [{"type": "text", "text": st.session_state.sys_msg + "\n\nسؤال الطالب: " + full_user_query}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}]}]
                        completion = client.chat.completions.create(model="qwen/qwen3.8-27b", messages=vision_messages, temperature=0.4)
                    else:
                        api_messages = [{"role": "system", "content": st.session_state.sys_msg}] + [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]] + [{"role": "user", "content": full_user_query}]
                        completion = client.chat.completions.create(model="openai/gpt-oss-120b", messages=api_messages, temperature=0.4)

                    reply = completion.choices[0].message.content
                    for old, new in [(r"\Omega", "Ω"), (r"\Delta", "Δ"), (r"\mu", "μ"), (r"\times", "×"), (r"\div", "÷"), (r"\pm", "±"), (r"\sqrt", "√")]:
                        reply = reply.replace(old, new)

                    reply = re.sub(r"\\(?:text|mathbf|mathrm)\{([^}]*)\}", r"\1", reply)
                    for ch in [r"\(", r"\)", r"\[", r"\]", "$", "{", "}"]:
                        reply = reply.replace(ch, "")
  


                    st.markdown(reply)

                    score_match = re.search(r"(\d+)\s*/\s*10|(\d+)\s*من\s*10", reply)
                    score_val = score_match.group(1) or score_match.group(2) if score_match else "مكتمل"

                    if score_val == "10":
                        st.snow()
                        st.success("🌟 أسطورة سيريوس! درجة كاملة 10/10 — أنت نجم ساطع في سماء التفوق! ✨")

                    if db_connected and (any(k in final_prompt for k in ["تقييم", "تقرير"]) or "الكنز العلمي" in reply):
                        try:
                            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                            clean_note = reply[:120].replace("\n", " ") + "..."
                            students_sheet.append_row([st.session_state.student_name, section, final_prompt[:60], f"{score_val}/10" if score_val != "مكتمل" else "مكتمل", clean_note, now_str, st.session_state.student_code])
                            st.toast("✅ تم إرسال تقييمك ودرجتك إلى سجل أستاذك بنجاح!")
                        except Exception:
                            pass

            st.session_state.messages.append({"role": "assistant", "content": reply})
