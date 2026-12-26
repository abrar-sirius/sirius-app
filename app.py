import streamlit as st
from groq import Groq
import base64
from pypdf import PdfReader
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import re
import json
from PIL import Image
import io
import wave

st.set_page_config(page_title="سيريوس", page_icon="✨", layout="centered")

def shrink_img(f, max_dim=768, q=65):
    img = Image.open(f).convert("RGB")
    img.thumbnail((max_dim, max_dim))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=q)
    return base64.b64encode(buf.getvalue()).decode("utf-8")

def media_to_db(img_f, aud_f):
    img_str, aud_str = "", ""
    if img_f is not None:
        try:
            s = shrink_img(img_f, max_dim=480, q=50)
            if len(s) < 45000:
                img_str = s
        except Exception:
            pass
    if aud_f is not None:
        try:
            raw = aud_f.getvalue()
            b64_raw = base64.b64encode(raw).decode("utf-8")
            if len(b64_raw) < 45000:
                aud_str = b64_raw
            else:
                with wave.open(io.BytesIO(raw), "rb") as w:
                    rate, ch, sw, frames = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.readframes(w.getnframes())
                step = max(1, rate // 8000)
                mono = frames[::sw * ch * step]
                out = io.BytesIO()
                with wave.open(out, "wb") as wo:
                    wo.setnchannels(1)
                    wo.setsampwidth(1)
                    wo.setframerate(rate // step)
                    wo.writeframes(mono)
                s_a = base64.b64encode(out.getvalue()).decode("utf-8")
                if len(s_a) < 45000:
                    aud_str = s_a
        except Exception:
            pass
    return img_str, aud_str

def run_vision_ai(client, prompt_text, b64_image, temp=0.15):
    candidates = ["qwen/qwen3.8-27b", "meta-models/muse-spark-open"]
    try:
        live_ids = [m.id for m in client.models.list().data]
        for mid in live_ids:
            if any(k in mid.lower() for k in ["qwen3.8", "muse-spark", "vision", "vl"]) and mid not in candidates:
                candidates.append(mid)
    except Exception:
        pass
    msgs = [{"role": "user", "content": [
        {"type": "text", "text": prompt_text},
        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_image}"}}
    ]}]
    last_err = None
    for m_id in candidates:
        try:
            res = client.chat.completions.create(model=m_id, messages=msgs, temperature=temp)
            return res.choices[0].message.content
        except Exception as e:
            last_err = e
            continue
    raise last_err

def run_text_ai(client, sys_prompt, user_prompt, temp=0.15):
    candidates = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "minimaxai/minimax-m2.7"]
    last_err = None
    for m_id in candidates:
        try:
            res = client.chat.completions.create(
                model=m_id,
                messages=[{"role": "system", "content": sys_prompt}, {"role": "user", "content": user_prompt}],
                temperature=temp
            )
            return res.choices[0].message.content
        except Exception as e:
            last_err = e
            continue
    raise last_err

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
            new_t_code = st.text_input("3️⃣ اختر كودك الموحد (مثال: PHY-2026):").strip().upper()
            new_t_places = st.text_input("4️⃣ اكتب أماكن تدريسك أو مجاميعك (افصل بينها بفاصلة ، مثال: مدرسة النور، معهد القمة، إلكتروني):")
            new_t_pass = st.text_input("5️⃣ اختر رمزاً سرياً لدخولك الخاص:", type="password").strip()
            if st.button("🚀 إنشاء حسابي الآن"):
                if new_t_name.strip() and new_t_sub.strip() and new_t_code and new_t_places.strip() and new_t_pass:
                    existing = teachers_sheet.get_all_records()
                    if any(str(r.get("كود الأستاذ", "")).strip().upper() == new_t_code for r in existing):
                        st.error("⚠️ هذا الكود مستخدم من قبل أستاذ آخر.")
                    elif any(str(r.get("الرمز السري", "")).strip() == new_t_pass for r in existing) or new_t_pass == "ABRAR2026":
                        st.error("⚠️ هذا الرمز السري مستخدم.")
                    else:
                        clean_places = "، ".join([p.strip() for p in new_t_places.replace(",", "،").split("،") if p.strip()])
                        teachers_sheet.append_row([new_t_name.strip(), new_t_pass, new_t_code, new_t_sub.strip(), clean_places])
                        st.balloons()
                        st.success(f"🎉 تم إنشاء حسابك بنجاح يا **{new_t_name}**! كودك هو **`{new_t_code}`** وأماكن تدريسك: **{clean_places}**.")
                else:
                    st.warning("⚠️ يرجى ملء جميع الحقول الخمسة.")
        else:
            teacher_pass = st.text_input("أدخل رمزك السري:", type="password")
            all_teachers = teachers_sheet.get_all_records()
            matched_teacher = next((t for t in all_teachers if str(t.get("الرمز السري", "")).strip() == teacher_pass), None)
            if teacher_pass == "ABRAR2026":
                st.success("👑 أهلاً بكِ **أبرار عباس (المديرة العامة للمنصة)**!")
                st.markdown("### 📋 الأساتذة المسجلون:")
                st.dataframe(all_teachers, use_container_width=True)
                st.markdown("### 📊 سجلات واجبات الطلاب:")
                clean_all = [{k: v for k, v in r.items() if k not in ["صورة الحل", "بصمة الحل"]} for r in students_sheet.get_all_records()]
                st.dataframe(clean_all, use_container_width=True)
            elif matched_teacher:
                vals = list(matched_teacher.values())
                teacher_name = matched_teacher.get("اسم الأستاذ", vals[0])
                class_code = str(matched_teacher.get("كود الأستاذ", vals[2])).strip().upper()
                teacher_sub = str(matched_teacher.get("المادة", vals[3])).strip()
                raw_places = str(matched_teacher.get("أماكن التدريس", vals[4] if len(vals) > 4 else "عام")).strip()
                places_list = [p.strip() for p in raw_places.replace(",", "،").split("،") if p.strip()] or ["عام"]

                st.success(f"✅ أهلاً بك **{teacher_name}** ({teacher_sub}) | كودك: **`{class_code}`**")
                tab1, tab2 = st.tabs(["📝 نشر واجب لمكان محدد", "📊 جداول درجات الطلاب حسب المكان"])
                with tab1:
                    target_place = st.selectbox("📍 اختر المكان / المجموعة المستهدفة بالواجب:", places_list + ["الكل"])
                    duty_title = st.text_input("عنوان الواجب:")
                    duty_text = st.text_area("نص سؤال الواجب (أو ملاحظاتك حول الصور):")
                    duty_images = st.file_uploader("📸 إرفاق صور الواجب:", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
                    if st.button("🚀 نشر الواجب الآن"):
                        if duty_title.strip() and (duty_text.strip() or duty_images):
                            with st.spinner("جاري نشر الواجب..."):
                                try:
                                    extracted_imgs = ""
                                    if duty_images:
                                        client_v = Groq(api_key=GROQ_API_KEY)
                                        for idx, img_f in enumerate(duty_images, 1):
                                            b64 = shrink_img(img_f)
                                            ans_v = run_vision_ai(client_v, "استخرج نص المسألة الموجودة في هذه الصورة بدقة:", b64, temp=0.2)
                                            extracted_imgs += f"\n\n[صورة الواجب {idx}]:\n" + ans_v
                                    full_body = (duty_text.strip() + extracted_imgs).strip()
                                    code_tag = f"{class_code} | {target_place}"
                                    duties_sheet.append_row([teacher_sub, duty_title, full_body, datetime.now().strftime("%Y-%m-%d %H:%M"), code_tag])
                                    st.balloons()
                                    st.success(f"🎉 تم نشر الواجب بنجاح لطلاب **{target_place}**!")
                                except Exception:
                                    st.warning("⚠️ حدث ضغط مؤقت على السيرفر أثناء قراءة الصورة، يرجى المحاولة مرة أخرى بعد 15 ثانية.")
                        else:
                            st.warning("⚠️ يرجى كتابة عنوان الواجب وإدخال نص أو صورة.")
                with tab2:
                    if st.button("🔄 تحديث جميع الجداول"):
                        st.rerun()
                    all_recs = students_sheet.get_all_records()
                    for place in places_list:
                        st.markdown(f"### 📍 جدول طلاب: {place}")
                        place_records = [
                            r for r in all_recs
                            if str(r.get("كود الأستاذ", "")).strip().upper() == f"{class_code} | {place}".upper()
                        ]
                        if place_records:
                            clean_rows = [{k: v for k, v in r.items() if k not in ["صورة الحل", "بصمة الحل"]} for r in place_records]
                            st.dataframe(clean_rows, use_container_width=True)
                            for r in place_records:
                                img_b64 = str(r.get("صورة الحل", "")).strip()
                                aud_b64 = str(r.get("بصمة الحل", "")).strip()
                                if img_b64 or aud_b64:
                                    s_n = r.get("اسم الطالب", list(r.values())[0])
                                    d_t = r.get("عنوان الواجب", list(r.values())[2])
                                    with st.expander(f"📎 مرفقات حل الطالب: {s_n} ({d_t})"):
                                        if img_b64:
                                            st.image(base64.b64decode(img_b64), caption="صورة ورقة الحل", width=350)
                                        if aud_b64:
                                            st.audio(base64.b64decode(aud_b64), format="audio/wav")
                        else:
                            st.info(f"لا توجد واجبات مسلّمة في ({place}) بعد.")
                        st.divider()
            elif teacher_pass != "":
                st.error("❌ الرمز السري غير صحيح!")
else:
    if "student_name" not in st.session_state:
        st.session_state.student_name = ""
    if "student_code" not in st.session_state:
        st.session_state.student_code = ""
    if "student_place" not in st.session_state:
        st.session_state.student_place = ""

    if not st.session_state.student_name:
        st.info("👋 أهلاً بك في منصة سيريوس! أدخل اسمك الثلاثي وكود أستاذك:")
        name_input = st.text_input("1️⃣ اسمك الثلاثي:")
        code_input = st.text_input("2️⃣ كود أستاذك (مثال: PHY-2026):").strip().upper()

        detected_places = []
        if db_connected and code_input:
            all_t = teachers_sheet.get_all_records()
            found_t = next((t for t in all_t if str(t.get("كود الأستاذ", "")).strip().upper() == code_input), None)
            if found_t:
                vals = list(found_t.values())
                raw_p = str(found_t.get("أماكن التدريس", vals[4] if len(vals) > 4 else "عام")).strip()
                detected_places = [p.strip() for p in raw_p.replace(",", "،").split("،") if p.strip()]

        if detected_places:
            selected_place = st.selectbox("3️⃣ اختر مدرستك / مكان دراستك مع الأستاذ:", detected_places)
        else:
            selected_place = st.text_input("3️⃣ اكتب اسم مدرستك / مكان دراستك:")

        if st.button("🚀 عرض واجباتي الآن"):
            if name_input.strip() and code_input and selected_place.strip():
                st.session_state.student_name = name_input.strip()
                st.session_state.student_code = code_input
                st.session_state.student_place = selected_place.strip()
                st.balloons()
                st.rerun()
            else:
                st.warning("⚠️ يرجى إكمال جميع الحقول الثلاثة.")
    else:
        col_name, col_out = st.columns([3, 1])
        with col_name:
            st.success(f"🎓 الطالب: **{st.session_state.student_name}** | 🏷️ الكود: **`{st.session_state.student_code}`** | 📍 المكان: **{st.session_state.student_place}**")
        with col_out:
            if st.button("تغيير البيانات"):
                st.session_state.student_name = ""
                st.session_state.student_code = ""
                st.session_state.student_place = ""
                st.rerun()

        if db_connected:
            all_duties = duties_sheet.get_all_records()
            my_tag = f"{st.session_state.student_code} | {st.session_state.student_place}".upper()
            all_tag = f"{st.session_state.student_code} | الكل".upper()
            sub_duties = [
                d for d in all_duties
                if str(d.get("كود الأستاذ", "")).strip().upper() in [my_tag, all_tag]
            ]

            if not sub_duties:
                st.info(f"لا توجد واجبات منشورة حالياً لمجموعة (**{st.session_state.student_place}**).")
            else:
                duty_options = [f"{d['المادة']} - {d['عنوان الواجب']} ({d['التاريخ']})" for d in sub_duties]
                selected_label = st.selectbox("📌 اختر الواجب المطلوب حله:", duty_options)
                selected_duty = sub_duties[duty_options.index(selected_label)]

                st.warning(f"**تفاصيل الواجب المطلوب:**\n\n{selected_duty['نص الواجب']}")

                st.markdown("### 📤 إرسال حل الواجب إلى الأستاذ")
                ans_text = st.text_area("✍️ اكتب خطوات حلك وإجابتك النهائية هنا:")
                col1, col2 = st.columns(2)
                with col1:
                    uploaded_image = st.file_uploader("📸 أو أرفق صورة ورقة الحل:", type=["jpg", "jpeg", "png"])
                with col2:
                    uploaded_pdf = st.file_uploader("📄 أو أرفق ملف PDF:", type=["pdf"])
                audio_value = st.audio_input("🎙️ أو سجّل حلك ببصمة صوتية:")

                if st.button("🚀 إرسال الحل النهائي للأستاذ"):
                    if ans_text.strip() or uploaded_image or uploaded_pdf or audio_value:
                        with st.spinner("جاري استلام حلك وتقييمه وإرساله للأستاذ..."):
                            try:
                                client = Groq(api_key=GROQ_API_KEY)
                                student_answer_full = ans_text.strip()

                                if audio_value is not None:
                                    trans = client.audio.transcriptions.create(
                                        file=("voice.wav", audio_value.getvalue()),
                                        model="whisper-large-v3-turbo",
                                        language="ar"
                                    )
                                    student_answer_full += f"\n[بصمة صوتية]: {trans.text}"

                                if uploaded_pdf is not None:
                                    reader = PdfReader(uploaded_pdf)
                                    pdf_txt = "".join([p.extract_text() or "" for p in reader.pages[:5]])
                                    if pdf_txt.strip():
                                        student_answer_full += f"\n[ملف PDF]: {pdf_txt[:2000]}"

                                eval_instruction = (
                                    f"أنت مصحح آلي دقيق. قارن إجابة الطالب بسؤال الواجب وحدد هل الإجابة صحيحة أم خاطئة مع الدرجة من 10.\n"
                                    f"سؤال الواجب: {selected_duty['نص الواجب']}\n"
                                    f"اكتب ردك بصيغة تقرير مختصر جداً للأستاذ فقط كالتالي:\n"
                                    f"الدرجة: X/10 | الحالة: (صحيح / خطأ) | ملخص حل الطالب: (اكتب هنا نص أو ملخص خطوات إجابة الطالب بوضوح ليراها الأستاذ)."
                                )

                                if uploaded_image is not None:
                                    b64_img = shrink_img(uploaded_image)
                                    teacher_report = run_vision_ai(
                                        client,
                                        eval_instruction + f"\nإجابة الطالب المكتوبة: {student_answer_full}",
                                        b64_img,
                                        temp=0.1
                                    )
                                else:
                                    teacher_report = run_text_ai(
                                        client,
                                        eval_instruction,
                                        f"إجابة الطالب: {student_answer_full}",
                                        temp=0.1
                                    )

                                score_match = re.search(r"(\d+)\s*/\s*10", teacher_report)
                                score_str = f"{score_match.group(1)}/10" if score_match else "مُقيّم"

                                full_note_for_teacher = f"إجابة الطالب: {student_answer_full if student_answer_full else '[حل مرفق كصورة]'} || التقييم: {teacher_report}".replace("\n", " ")
                                full_code_tag = f"{st.session_state.student_code} | {st.session_state.student_place}"

                                img_db, aud_db = media_to_db(uploaded_image, audio_value)
                                students_sheet.append_row([
                                    st.session_state.student_name,
                                    selected_duty["المادة"],
                                    selected_duty["عنوان الواجب"],
                                    score_str,
                                    full_note_for_teacher,
                                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                                    full_code_tag,
                                    img_db,
                                    aud_db
                                ])

                                if score_str == "10/10":
                                    st.snow()
                                else:
                                    st.balloons()

                                st.success("✅ **تم إرسال حل واجبك وتقييم حلك ودرجتك إلى أستاذك بنجاح!**")
                            except Exception:
                                st.warning("⚠️ حدث ضغط مؤقت على السيرفر أثناء التقييم، يرجى الضغط على إرسال مرة أخرى بعد 15 ثانية.")
                    else:
                        st.warning("⚠️ يرجى كتابة حلك أو إرفاق صورة/ملف/بصمة صوتية قبل الإرسال.")
