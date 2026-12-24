import streamlit as st
from groq import Groq

st.set_page_config(page_title="الأستاذ الإلكتروني: سيريوس", page_icon="🚀", layout="centered")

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
        welcome = "أهلاً بك يا بطل في مسار **الفيزياء (السادس العلمي)** ⚡! تحب نشرح موضوع جديد، لو نحل مسألة وزارية خطوة بخطوة، لو نبدي **امتحان** تحدي؟"
    elif "الرياضيات" in track:
        sys_msg = BASE_PROMPT + "\n[تنبيه: الطالب اختار مسار الرياضيات للسادس العلمي العراقي. التزم بالرياضيات حصراً]."
        welcome = "أهلاً بك يا بطل في مسار **الرياضيات (السادس العلمي)** 📐! شنو الموضوع أو المسألة اللي حاب نشتغل عليها اليوم؟"
    else:
        sys_msg = BASE_PROMPT + "\n[تنبيه: الطالب اختار مسار SAT Math الدولي. تحدث بالإنجليزية واشرح الاختصارات]."
        welcome = "Welcome to **SAT Math Training** 🌍! Ready to solve a problem, learn a shortcut, or take a quick quiz?"
        
    st.session_state.sys_msg = sys_msg
    st.session_state.messages.append({"role": "assistant", "content": welcome})

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("اكتب سؤالك أو خطوات حلك هنا..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
        
    client = Groq(api_key=GROQ_API_KEY)
    api_messages = [{"role": "system", "content": st.session_state.sys_msg}] + [
        {"role": m["role"], "content": m["content"]} for m in st.session_state.messages
    ]
    
    with st.chat_message("assistant"):
        with st.spinner("سيريوس يفكر..."):
            completion = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=api_messages,
                temperature=0.4
            )
            reply = completion.choices[0].message.content
            st.markdown(reply)
            
    st.session_state.messages.append({"role": "assistant", "content": reply})
