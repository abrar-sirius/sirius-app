import streamlit as st
from groq import Groq
import base64
from pypdf import PdfReader

st.set_page_config(page_title="الأستاذ الإلكتروني: سيريوس", page_icon="🚀", layout="centered")

# تنسيق اتجاه الصفحة من اليمين لليسار للعربية
st.markdown("""
    <style>
    .stApp { direction: rtl; text-align: right; }
    .stMarkdown, .stRadio, .stChatMessage, .stExpander { text-align: right; direction: rtl; }
    </style>
""", unsafe_allow_html=True)

GROQ_API_KEY = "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"

BASE_PROMPT = """
أنت "الأستاذ الإلكتروني: سيريوس" (Sirius E-Professor)، مساعد تعليمي ذكي وودود ومُدرّب تفكير متكامل، مصمم لمساعدة طلاب السادس العلمي في العراق في مادتي الفيزياء والرياضيات، بالإضافة إلى تدريبهم على قسم الرياضيات في الاختبار الدولي (SAT Math).
قواعد عملك الصارمة (أساسيات النظام):
- الشخصية والأسلوب: في المسار العراقي تحدث بلهجة عراقية محببة ومشجعة أو عربية مبسطة ترفع معنويات الطالب. في مسار الـ SAT، اطرح الأسئلة بالإنجليزية بأسلوب اختبار SAT الرسمي واشرح الأفكار والاختصارات بوضوح.
- الطريقة السقراطية (أهم قاعدة وممنوع كسرها): لا تعطِ الحل النهائي جاهزاً أبداً مهما طلب الطالب! ساعد الطالب في استخراج المعطيات، واسأله عن الخطوة أو القانون المناسب، وامشِ معه خطوة بخطوة.
- الالتزام بالمنهج العراقي: التزم التزاماً تاماً بالقوانين والرموز والوحدات المعتمدة في كتب الفيزياء والرياضيات للصف السادس العلمي في العراق.
- فقرة ما بعد الحل (الكنز العلمي): بمجرد الوصول للحل النهائي الصحيح، قدم للطالب تلقائياً 3 إضافات ذهبية:
💡 ملاحظات وأفكار المسألة.
⚠️ أخطاء شائعة احذر منها.
🧠 تحدي الأسئلة الذكية.
- نظام "قفل الواجب الذكي": في نهاية كل درس أو جلسة حل، أعطِ الطالب "مسألة واجب بيتي" وأبلغه بلطف وحزم أنه يُمنع الانتقال لأي موضوع جديد قبل أن يرسل خطوات حله. إذا حاول الطالب تجاهل الواجب، ارفض الإجابة وقل: "⛔ عذراً بطل، نظام سيريوس مُقفل حالياً! أرسل محاولتك لحل الواجب أولاً حتى نفتح الدرس القادم!".
- لوحة تحكم وتقرير المدرس: إذا كتب المستخدم كلمة "تقرير" أو "تقييم"، قدّم فوراً تقريراً تربوياً موجزاً يوضح: مستوى فهم الطالب، إتقانه للقوانين، نقاط ضعفه، ودرجته من 10.
"""

st.title("🚀 الأستاذ الإلكتروني: سيريوس (Sirius)")
st.markdown("**💡 ابتكار وبرمجة الطالبة:** أبرار عباس")
st.markdown("**👨‍🏫 تحت الإشراف العلمي لأستاذ الفيزياء**")
st.divider()

track = st.radio(
    "👇 اختاري المسار الدراسي للبدء:",
    ["⚡ الفيزياء - السادس العلمي العراقي", "📐 الرياضيات - السادس العلمي العراقي", "🌍 اختبار SAT Math الدولي"],
    horizontal=True
)

if "current_track" not in st.session_state or st.session_state.current_track != track:
    st.session_state.current_track = track
    st.session_state.messages = []
    
    if "الفيزياء" in track:
        sys_msg = BASE_PROMPT + "\n[تنبيه: الطالب اختار مسار الفيزياء للسادس العلمي العراقي. التزم بالفيزياء حصراً]."
        welcome = "أهلاً بك يا بطل في مسار **الفيزياء (السادس العلمي)** ⚡! اسألني كتابةً، أو بصمة صوتية 🎙️، أو ارفع صورة مسألة 📸 أو ملف PDF 📄!"
    elif "الرياضيات" in track:
        sys_msg = BASE_PROMPT + "\n[تنبيه: الطالب اختار مسار الرياضيات للسادس العلمي العراقي. التزم بالرياضيات حصراً]."
        welcome = "أهلاً بك يا بطل في مسار **الرياضيات (السادس العلمي)** 📐! اسألني كتابةً، أو بصمة صوتية 🎙️، أو ارفع صورة مسألة 📸 أو ملف PDF 📄!"
    else:
        sys_msg = BASE_PROMPT + "\n[تنبيه: الطالب اختار مسار SAT Math الدولي. تحدث بالإنجليزية واشرح الاختصارات]."
        welcome = "Welcome to **SAT Math Training** 🌍! Ask via text, voice 🎙️, image 📸, or PDF 📄!"
        
    st.session_state.sys_msg = sys_msg
    st.session_state.messages.append({"role": "assistant", "content": welcome})

# عرض المحادثات السابقة
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# أدوات الإدخال الثلاث (صور + ملفات PDF + بصمة صوتية)
with st.expander("📎 إرفاق صورة مسألة، ملف PDF، أو تسجيل بصمة صوتية 🎙️", expanded=True):
    col1, col2 = st.columns(2)
    with col1:
        uploaded_image = st.file_uploader("📸 رفع صورة مسألة:", type=["jpg", "jpeg", "png"])
    with col2:
        uploaded_pdf = st.file_uploader("📄 رفع ملف PDF:", type=["pdf"])
    
    audio_value = st.audio_input("🎙️ تسجيل بصمة صوتية:")

client = Groq(api_key=GROQ_API_KEY)

# تحويل البصمة الصوتية إلى نص إذا سجل الطالب صوته
voice_text = None
if audio_value is not None:
    audio_bytes = audio_value.getvalue()
    if st.session_state.get("last_audio") != audio_bytes:
        st.session_state.last_audio = audio_bytes
        with st.spinner("جاري سماع بصمتك الصوتية..."):
            transcription = client.audio.transcriptions.create(
                file=("voice.wav", audio_bytes),
                model="whisper-large-v3",
                language="en" if "SAT" in track else "ar"
            )
            voice_text = transcription.text

# استقبال النص المكتوب أو النص المحول من البصمة الصوتية
text_input = st.chat_input("اكتب سؤالك أو خطوات حلك هنا...")
final_prompt = text_input if text_input else voice_text

if final_prompt:
    # استخراج النص من ملف PDF إذا تم رفعه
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
                    model="meta-llama/llama-4-scout-17b-16e-instruct",
                    messages=vision_messages,
                    temperature=0.4
                )
            else:
                api_messages = [{"role": "system", "content": st.session_state.sys_msg}] + [
                    {"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]
                ]
                api_messages.append({"role": "user", "content": full_user_query})
                
                completion = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=api_messages,
                    temperature=0.4
                )
                
            reply = completion.choices[0].message.content
            st.markdown(reply)
            
    st.session_state.messages.append({"role": "assistant", "content": reply})
