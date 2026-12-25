import streamlit as st
from groq import Groq
import base64
from pypdf import PdfReader
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import re
import json

st.set_page_config(page_title="الأستاذ الإلكتروني: سيريوس V2.0", page_icon="🚀", layout="centered")

st.markdown("<style>.stApp { direction: rtl; text-align: right; } .stMarkdown, .stRadio, .stChatMessage, .stExpander, .stTextInput, .stTextArea, .stSelectbox { text-align: right; direction: rtl; }</style>", unsafe_allow_html=True)

GROQ_API_KEY = st.secrets["GROQ_API_KEY"]

# قاموس أكواد المدرسين: الرمز السري -> (اسم الأستاذ، كود الصف الخاص به)
TEACHER_CODES = {
    "2026": ("أستاذ الفيزياء المشرف", "PHY-2026"),
    "MATH26": ("أستاذ الرياضيات", "MATH-2026"),
    "SAT26": ("أستاذ SAT Math", "SAT-2026")
}

@st.cache_resource
def get_sheets():
    p = "https" + "://"
    g = "googleapis" + ".com/"
    scopes = [p + "www." + g + "auth/spreadsheets", p + "www." + g + "auth/drive"]
    creds_dict = json.loads(st.secrets["GCP_JSON"])
    creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
    gc = gspread.authorize(creds)
    sh = gc.open("Sirius_Database")
    return sh.worksheet("Students"), sh.worksheet("Duties")

try:
    students_sheet, duties_sheet = get_sheets()
    db_connected = True
except Exception as e:
    db_connected = False
    db_error = str(e)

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

st.title("🚀 الأستاذ الإلكتروني: سيريوس (Sirius V2.0)")
st.markdown("**💡 ابتكار وبرمجة الطالبة:** أبرار عباس | **👨‍🏫 تحت الإشراف العلمي لأستاذ الفيزياء**")
st.divider()

role = st.radio("👤 اختر صفة الدخول:", ["🎓 بوابة الطالب", "👨‍🏫 بوابة الأستاذ (الواجبات ومتابعة الطلاب)"], horizontal=True)

if "الأستاذ" in role:
    st.subheader("🔐 بوابة الأستاذ المشرف")
    teacher_pass = st.text_input("أدخل الرمز السري الخاص بك:", type="password", placeholder="أدخل رمز الأستاذ السري...")
    if teacher_pass in TEACHER_CODES:
        teacher_name, class_code = TEACHER_CODES[teacher_pass]
        st.success(f"✅ أهلاً بك **{teacher_name}**! كود صفك الخاص للطلاب هو: **`{class_code}`**")
        if not db_connected:
            st.error(f"⚠️ تعذر الاتصال بقاعدة البيانات: {db_error}")
        else:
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
                                    res = client_v.chat.completions.create(
                                        model="qwen/qwen3.8-27b",
                                        messages=[{"role": "user", "content": [
                                            {"type": "text", "text": "استخرج نص ومعطيات المسألة الرياضية أو الفيزيائية الموجودة في هذه الصورة بدقة كاملة باللغة العربية:"},
                                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
                                        ]}],
                                        temperature=0.2
                                    )
                                    extracted_from_imgs += f"\n\n[محتوى صورة الواجب رقم {idx}]:\n" + res.choices[0].message.content
                            full_duty_body = (duty_text.strip() + extracted_from_imgs).strip()
                            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                            duties_sheet.append_row([duty_subject, duty_title, full_duty_body, now_str, class_code])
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

    if not st.session_state.student_name:
        st.info("👋 أهلاً بك يا بطل! سجّل اسمك الثلاثي وكود أستاذك (أو اكتب كلمة: عام) للبدء:")
        name_input = st.text_input("1️⃣ اكتب اسمك الثلاثي هنا:")
        code_input = st.text_input("2️⃣ اكتب كود أستاذك (مثال: PHY-2026) أو اكتب (عام):", value="عام")
        if st.button("🚀 ابدأ الدراسة الآن"):
            if name_input.strip():
                st.session_state.student_name = name_input.strip()
                st.session_state.student_code = code_input.strip().upper() if code_input.strip() else "عام"
                st.rerun()
            else:
                st.warning("⚠️ يرجى كتابة اسمك أولاً.")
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
                sub_duties = [
                    d for d in all_duties
                    if d.get("المادة") == target_sub and str(d.get("كود الأستاذ", "")).strip().upper() == st.session_state.student_code
                ]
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
                    transcription = client.audio.transcriptions.create(
                        file=("voice.wav", audio_bytes),
                        model="whisper-large-v3-turbo",
                        language="en" if "SAT" in section else "ar"
                    )
                    voice_text = transcription.text

        text_input = st.chat_input("اكتب سؤالك، خطوات حلك، أو اكتب كلمة (تقييم) لحفظ درجتك للأستاذ...")
        final_prompt = ministerial_trigger if ministerial_trigger else (text_input if text_input else voice_text)

        if final_prompt:
            pdf_context = ""
            if uploaded_pdf is not None:
                reader = PdfReader(uploaded_pdf)
                extracted = ""
                for page in reader.pages[:5]:
                    extracted += page.extract_text() or ""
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
                        bytes_data = uploaded_image.getvalue()
                        base64_image = base64.b64encode(bytes_data).decode("utf-8")
                        vision_messages = [
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": st.session_state.sys_msg + "\n\nسؤال الطالب: " + full_user_query},
                                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                                ]
                            }
                        ]
                        completion = client.chat.completions.create(
                            model="qwen/qwen3.8-27b",
                            messages=vision_messages,
                            temperature=0.4
                        )
                    else:
                        api_messages = [{"role": "system", "content": st.session_state.sys_msg}] + [
                            {"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]
                        ]
                        api_messages.append({"role": "user", "content": full_user_query})
                        completion = client.chat.completions.create(
                            model="openai/gpt-oss-120b",
                            messages=api_messages,
                            temperature=0.4
                        )

                    reply = completion.choices[0].message.content
                    st.markdown(reply)

                    if db_connected and (any(k in final_prompt for k in ["تقييم", "تقرير"]) or "الكنز العلمي" in reply):
                        try:
                            score_match = re.search(r"(\d+)\s*/\s*10|(\d+)\s*من\s*10", reply)
                            score_val = score_match.group(1) or score_match.group(2) if score_match else "مكتمل"
                            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                            clean_note = reply[:120].replace("\n", " ") + "..."
                            students_sheet.append_row([
                                st.session_state.student_name,
                                section,
                                final_prompt[:60],
                                f"{score_val}/10" if score_val != "مكتمل" else "مكتمل",
                                clean_note,
                                now_str,
                                st.session_state.student_code
                            ])
                            st.toast("✅ تم إرسال تقييمك ودرجتك إلى سجل أستاذك بنجاح!")
                        except Exception:
                            pass

            st.session_state.messages.append({"role": "assistant", "content": reply})
