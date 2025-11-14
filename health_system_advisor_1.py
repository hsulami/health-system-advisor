import streamlit as st
from typing import List, Dict, Tuple
import time
from sympy import symbols, And, Or
from sympy.logic import satisfiable
from sympy.logic.boolalg import to_cnf
from itertools import combinations

# Page configuration
st.set_page_config(
    page_title="🏋️ Health System Advisor with FOL",
    page_icon="🏋️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Model ---

# Initialize session state
if 'knowledge_base' not in st.session_state:
    st.session_state.knowledge_base = {}
if 'custom_rules' not in st.session_state:
    st.session_state.custom_rules = []

# Define health assessment questions for FOL
HEALTH_QUESTIONS = [
    # Health Status
    {"key": "overweight", "text": "هل تعاني من زيادة في الوزن؟"},
    {"key": "underweight", "text": "هل تعاني من نقص في الوزن؟"},
    {"key": "diabetes", "text": "هل تعاني من مرض السكري؟"},
    {"key": "high_blood_pressure", "text": "هل تعاني من ارتفاع ضغط الدم؟"},
    {"key": "heart_disease", "text": "هل تعاني من أمراض القلب؟"},
    {"key": "joint_pain", "text": "هل تعاني من آلام المفاصل؟"},
    
    # Activity Level
    {"key": "sedentary", "text": "هل نمط حياتك يتسم بقلة الحركة (جلوس معظم اليوم)؟"},
    {"key": "moderately_active", "text": "هل تمارس نشاطًا بدنيًا معتدلًا (مشي، حركة يومية)؟"},
    {"key": "very_active", "text": "هل تمارس نشاطًا بدنيًا عاليًا (رياضة منتظمة)؟"},
    
    # Resources & Capabilities
    {"key": "limited_time", "text": "هل وقتك المتاح للرياضة محدود (أقل من 30 دقيقة يوميًا)؟"},
    {"key": "gym_access", "text": "هل لديك إمكانية الوصول إلى صالة رياضية؟"},
    {"key": "home_equipment", "text": "هل لديك معدات رياضية في المنزل؟"},
    {"key": "budget_limited", "text": "هل ميزانيتك للنظام الصحي محدودة؟"},
    
    # Goals
    {"key": "weight_loss", "text": "هل هدفك الأساسي هو خسارة الوزن؟"},
    {"key": "muscle_building", "text": "هل هدفك الأساسي هو بناء العضلات؟"},
    {"key": "fitness_improvement", "text": "هل هدفك الأساسي هو تحسين اللياقة البدنية العامة؟"},
    {"key": "health_maintenance", "text": "هل هدفك الأساسي هو الحفاظ على صحة جيدة؟"},
    
    # Preferences
    {"key": "prefer_low_carb", "text": "هل تفضل نظامًا غذائيًا منخفض الكربوهيدرات؟"},
    {"key": "prefer_high_protein", "text": "هل تفضل نظامًا غذائيًا عالي البروتين؟"},
    {"key": "vegetarian", "text": "هل أنت نباتي؟"}
]

HEALTH_SYMBOLS = {q["key"]: symbols(q["key"]) for q in HEALTH_QUESTIONS}

# Health factor name mapping
HEALTH_NAMES = {q["key"]: q["text"].split("؟")[0] for q in HEALTH_QUESTIONS}

# Built-in health system recommendation rules using FOL
BUILT_IN_RULES = [
    # Diet Plans
    {
        "name": "نظام الكيتو (Keto Diet)",
        "type": "diet",
        "conditions": ["overweight", "weight_loss", "prefer_low_carb"],
        "min_conditions": 2,
        "confidence": 0.85,
        "description": "نظام غذائي منخفض الكربوهيدرات وعالي الدهون، مناسب لخسارة الوزن السريعة."
    },
    {
        "name": "نظام البحر المتوسط (Mediterranean Diet)",
        "type": "diet",
        "conditions": ["heart_disease", "high_blood_pressure", "health_maintenance"],
        "min_conditions": 2,
        "confidence": 0.9,
        "description": "نظام غذائي صحي متوازن يعتمد على الخضروات، الفواكه، الأسماك، وزيت الزيتون."
    },
    {
        "name": "نظام عالي البروتين (High Protein Diet)",
        "type": "diet",
        "conditions": ["muscle_building", "prefer_high_protein", "very_active"],
        "min_conditions": 2,
        "confidence": 0.85,
        "description": "نظام غذائي يركز على البروتينات لبناء العضلات وتحسين الأداء الرياضي."
    },
    {
        "name": "نظام متوازن (Balanced Diet)",
        "type": "diet",
        "conditions": ["health_maintenance", "fitness_improvement", "moderately_active"],
        "min_conditions": 2,
        "confidence": 0.8,
        "description": "نظام غذائي متوازن يحتوي على جميع العناصر الغذائية بنسب صحية."
    },
    {
        "name": "نظام منخفض السعرات (Low-Calorie Diet)",
        "type": "diet",
        "conditions": ["overweight", "weight_loss", "sedentary"],
        "min_conditions": 2,
        "confidence": 0.75,
        "description": "نظام غذائي يركز على تقليل السعرات الحرارية لخسارة الوزن."
    },
    {
        "name": "نظام نباتي صحي (Healthy Vegetarian Diet)",
        "type": "diet",
        "conditions": ["vegetarian", "health_maintenance"],
        "min_conditions": 2,
        "confidence": 0.8,
        "description": "نظام غذائي نباتي متوازن يوفر جميع العناصر الغذائية الضرورية."
    },
    
    # Exercise Plans
    {
        "name": "تمارين HIIT (High-Intensity Interval Training)",
        "type": "exercise",
        "conditions": ["weight_loss", "limited_time", "fitness_improvement"],
        "min_conditions": 2,
        "confidence": 0.85,
        "description": "تمارين عالية الكثافة لفترات قصيرة، فعالة لحرق الدهون في وقت قصير."
    },
    {
        "name": "تمارين القوة (Strength Training)",
        "type": "exercise",
        "conditions": ["muscle_building", "gym_access", "very_active"],
        "min_conditions": 2,
        "confidence": 0.9,
        "description": "تمارين رفع الأثقال لبناء العضلات وزيادة القوة."
    },
    {
        "name": "تمارين الكارديو (Cardio Training)",
        "type": "exercise",
        "conditions": ["weight_loss", "fitness_improvement", "heart_disease"],
        "min_conditions": 2,
        "confidence": 0.8,
        "description": "تمارين هوائية لتحسين صحة القلب وحرق السعرات الحرارية."
    },
    {
        "name": "اليوغا والتمدد (Yoga & Stretching)",
        "type": "exercise",
        "conditions": ["joint_pain", "sedentary", "health_maintenance"],
        "min_conditions": 2,
        "confidence": 0.75,
        "description": "تمارين مرونة وتمدد لتحسين الحركة وتقليل آلام المفاصل."
    },
    {
        "name": "تمارين منزلية (Home Workout)",
        "type": "exercise",
        "conditions": ["home_equipment", "limited_time", "budget_limited"],
        "min_conditions": 2,
        "confidence": 0.8,
        "description": "تمارين يمكن ممارستها في المنزل بدون الحاجة لصالة رياضية."
    },
    {
        "name": "المشي اليومي (Daily Walking)",
        "type": "exercise",
        "conditions": ["sedentary", "joint_pain", "budget_limited"],
        "min_conditions": 2,
        "confidence": 0.7,
        "description": "المشي اليومي لمدة 30-60 دقيقة لتحسين الصحة العامة."
    },
    
    # Lifestyle Plans
    {
        "name": "نمط حياة نشط ومتوازن",
        "type": "lifestyle",
        "conditions": ["fitness_improvement", "moderately_active", "health_maintenance"],
        "min_conditions": 2,
        "confidence": 0.85,
        "description": "نمط حياة يجمع بين النشاط البدني المعتدل والتغذية المتوازنة."
    },
    {
        "name": "نمط حياة رياضي",
        "type": "lifestyle",
        "conditions": ["muscle_building", "very_active", "gym_access"],
        "min_conditions": 2,
        "confidence": 0.9,
        "description": "نمط حياة يركز على التمارين المكثفة والتغذية الرياضية."
    },
    {
        "name": "نمط حياة صحي للمبتدئين",
        "type": "lifestyle",
        "conditions": ["sedentary", "health_maintenance", "limited_time"],
        "min_conditions": 2,
        "confidence": 0.75,
        "description": "نمط حياة يبدأ بخطوات بسيطة لتحسين الصحة تدريجيًا."
    }
]

def build_fol_expression(rule: Dict) -> Tuple:
    """Build a First Order Logic expression for a health recommendation rule."""
    factors = [HEALTH_SYMBOLS[cond] for cond in rule["conditions"]]
    min_conditions = rule["min_conditions"]
    
    if len(factors) < min_conditions:
        return None, "Invalid rule"

    # Create expression for "at least min_conditions are true"
    combos = list(combinations(factors, min_conditions))
    expr = Or(*[And(*combo) for combo in combos])
    
    # Create a human-readable version
    condition_names = [HEALTH_NAMES.get(c.name, c.name) for c in factors]
    readable_combos = list(combinations(condition_names, min_conditions))
    combo_strs = ["(" + " ∧ ".join(combo) + ")" for combo in readable_combos]
    readable = " ∨ ".join(combo_strs)
    
    return expr, readable

def evaluate_fol_rule(rule: Dict, kb: Dict[str, bool]) -> Tuple[bool, float, List[str]]:
    """Evaluate a rule using FOL, returning satisfaction, confidence, and matched factors."""
    expr, _ = build_fol_expression(rule)
    if expr is None:
        return False, 0.0, []

    # Substitute known facts into the expression
    subs_dict = {HEALTH_SYMBOLS[s]: v for s, v in kb.items() if s in rule["conditions"]}
    
    if expr.subs(subs_dict) == True:
        matched_factors = [s for s, v in kb.items() if v and s in rule["conditions"]]
        confidence = rule["confidence"] * (len(matched_factors) / len(rule["conditions"]))
        return True, confidence, matched_factors
    
    return False, 0.0, []

def forward_chaining_fol(kb: Dict[str, bool], rules: List[Dict]) -> Dict[str, List[Tuple]]:
    """Apply forward chaining using FOL to generate recommendations."""
    recommendations = {"diet": [], "exercise": [], "lifestyle": []}
    
    for rule in rules:
        is_satisfied, confidence, matched_factors = evaluate_fol_rule(rule, kb)
        if is_satisfied:
            _, readable_expr = build_fol_expression(rule)
            rec_type = rule.get("type", "general")
            if rec_type in recommendations:
                recommendations[rec_type].append((
                    rule["name"],
                    confidence,
                    len(matched_factors),
                    len(rule["conditions"]),
                    matched_factors,
                    readable_expr,
                    rule.get("description", "")
                ))
    
    # Sort each category by confidence
    for rec_type in recommendations:
        recommendations[rec_type].sort(key=lambda x: x[1], reverse=True)
    
    return recommendations

def check_logical_consistency(kb: Dict[str, bool]) -> Tuple[bool, str]:
    """Check if the knowledge base is logically consistent."""
    if not kb:
        return True, "قاعدة المعرفة فارغة."
    
    facts = [HEALTH_SYMBOLS[s] if v else ~HEALTH_SYMBOLS[s] for s, v in kb.items()]
    if not satisfiable(And(*facts)):
        return False, "قاعدة المعرفة تحتوي على تناقضات!"
    return True, "قاعدة المعرفة متسقة منطقيًا."

# --- View ---

st.title("🏋️ مستشار النظام الصحي باستخدام المنطق من الدرجة الأولى")
st.markdown("نظام ذكي لاختيار النظام الغذائي والرياضي المناسب باستخدام `sympy` للمنطق الرسمي.")
st.markdown("---")

# Sidebar
st.sidebar.title("القائمة")
page = st.sidebar.radio(
    "انتقل إلى:",
    ["🏠 الرئيسية", "💬 التقييم الصحي", "📋 قاعدة المعرفة", 
     "🔍 التوصيات", "🧮 التعبيرات المنطقية", "➕ إضافة قاعدة مخصصة", "🔄 إعادة تعيين"]
)

st.sidebar.markdown("---")
st.sidebar.markdown("### 📊 إحصائيات الجلسة")
positive_factors = sum(1 for v in st.session_state.knowledge_base.values() if v)
st.sidebar.metric("العوامل المجمعة", positive_factors)
st.sidebar.metric("الأنظمة المتاحة", len(BUILT_IN_RULES) + len(st.session_state.custom_rules))
st.sidebar.metric("القواعد المخصصة", len(st.session_state.custom_rules))

is_consistent, consistency_msg = check_logical_consistency(st.session_state.knowledge_base)
st.sidebar.markdown(f"**حالة قاعدة المعرفة:** {'✅ متسقة' if is_consistent else '❌ غير متسقة'}")

# Page routing
if page == "🏠 الرئيسية":
    st.header("مرحبًا بك في مستشار النظام الصحي! 👋")
    st.markdown("""
    هذا التطبيق يوضح كيف يمكن استخدام **المنطق من الدرجة الأولى (FOL)** لبناء نظام توصية صحي ذكي.
    يستخدم التطبيق مكتبة `sympy` لإجراء الاستنتاج المنطقي.
    
    **كيف يعمل:**
    1.  تجيب على أسئلة حول حالتك الصحية وإمكانياتك وأهدافك.
    2.  كل إجابة تصبح حقيقة منطقية في **قاعدة المعرفة** (مثل: `overweight = True`).
    3.  قواعد التوصية، المكتوبة كـ **تعبيرات FOL**، يتم تقييمها مقابل قاعدة المعرفة.
    4.  إذا تم استيفاء شروط القاعدة، يتم اقتراح نظام صحي مناسب.
    
    انتقل إلى **التقييم الصحي** للبدء!
    """)
    st.warning("⚠️ هذا النظام لأغراض تعليمية فقط وليس بديلاً عن الاستشارة الطبية المتخصصة.")
    
    st.markdown("---")
    st.markdown("### 📚 ما ستتعلمه من هذا المشروع:")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        - تمثيل المعرفة الصحية كقواعد منطقية
        - الاستنتاج بالتسلسل الأمامي في FOL
        - بناء chatbots تفاعلية مع Streamlit
        """)
    with col2:
        st.markdown("""
        - استخدام SymPy للتحقق من satisfiability
        - التحقق من اتساق قاعدة المعرفة
        - تطبيق FOL في مشاكل العالم الحقيقي
        """)

elif page == "💬 التقييم الصحي":
    st.header("💬 التقييم الصحي")
    st.markdown("يرجى الإجابة على الأسئلة التالية. ستبني إجاباتك قاعدة المعرفة المنطقية.")
    
    # Group questions by category
    categories = {
        "الحالة الصحية": HEALTH_QUESTIONS[0:6],
        "مستوى النشاط": HEALTH_QUESTIONS[6:9],
        "الإمكانيات والموارد": HEALTH_QUESTIONS[9:13],
        "الأهداف": HEALTH_QUESTIONS[13:17],
        "التفضيلات": HEALTH_QUESTIONS[17:20]
    }
    
    for category, questions in categories.items():
        st.subheader(f"📌 {category}")
        for i, question in enumerate(questions):
            st.markdown(f"**{question['text']}**")
            
            answer = st.radio(
                "إجابتك:", ["اختر", "نعم", "لا"],
                key=f"q_{question['key']}",
                index=["اختر", "نعم", "لا"].index(
                    "نعم" if st.session_state.knowledge_base.get(question["key"]) is True else
                    "لا" if st.session_state.knowledge_base.get(question["key"]) is False else
                    "اختر"
                ),
                horizontal=True
            )
            
            if answer == "نعم":
                st.session_state.knowledge_base[question["key"]] = True
            elif answer == "لا":
                st.session_state.knowledge_base[question["key"]] = False
        
        st.markdown("---")

elif page == "📋 قاعدة المعرفة":
    st.header("📋 قاعدة المعرفة")
    st.markdown("هذه هي الحقائق المنطقية المجمعة من إجاباتك.")
    
    is_consistent, msg = check_logical_consistency(st.session_state.knowledge_base)
    st.info(f"**فحص الاتساق:** {msg}")

    if not st.session_state.knowledge_base:
        st.info("لم يتم جمع أي حقائق بعد. يرجى إكمال التقييم.")
    else:
        st.subheader("الحقائق:")
        for factor, value in st.session_state.knowledge_base.items():
            st.code(f"{factor} = {value}", language="python")

elif page == "🔍 التوصيات":
    st.header("🔍 التوصيات الصحية")
    st.markdown("يتم استنتاج التوصيات من خلال تطبيق قواعد FOL على قاعدة المعرفة.")
    
    if not st.session_state.knowledge_base:
        st.warning("يرجى إكمال التقييم للحصول على توصيات.")
    else:
        all_rules = BUILT_IN_RULES + st.session_state.custom_rules
        recommendations = forward_chaining_fol(st.session_state.knowledge_base, all_rules)
        
        has_recommendations = any(len(recs) > 0 for recs in recommendations.values())
        
        if not has_recommendations:
            st.info("لا يمكن استنتاج أي توصيات من العوامل الحالية.")
        else:
            # Diet Recommendations
            if recommendations["diet"]:
                st.subheader("🥗 الأنظمة الغذائية الموصى بها")
                for name, confidence, matched, total, matched_factors, fol_expr, description in recommendations["diet"]:
                    with st.expander(f"**{name}** - {confidence*100:.1f}% ثقة", expanded=True):
                        st.progress(confidence)
                        st.markdown(f"**الوصف:** {description}")
                        st.markdown(f"**العوامل المطابقة:** {matched}/{total}")
                        st.markdown(f"**القاعدة المنطقية:** `{fol_expr}`")
                        st.markdown("**مستوفاة من خلال:**")
                        for factor in matched_factors:
                            st.markdown(f"- `{factor} = True`")
            
            # Exercise Recommendations
            if recommendations["exercise"]:
                st.subheader("🏃 أنظمة التمارين الموصى بها")
                for name, confidence, matched, total, matched_factors, fol_expr, description in recommendations["exercise"]:
                    with st.expander(f"**{name}** - {confidence*100:.1f}% ثقة", expanded=True):
                        st.progress(confidence)
                        st.markdown(f"**الوصف:** {description}")
                        st.markdown(f"**العوامل المطابقة:** {matched}/{total}")
                        st.markdown(f"**القاعدة المنطقية:** `{fol_expr}`")
                        st.markdown("**مستوفاة من خلال:**")
                        for factor in matched_factors:
                            st.markdown(f"- `{factor} = True`")
            
            # Lifestyle Recommendations
            if recommendations["lifestyle"]:
                st.subheader("🌟 أنماط الحياة الموصى بها")
                for name, confidence, matched, total, matched_factors, fol_expr, description in recommendations["lifestyle"]:
                    with st.expander(f"**{name}** - {confidence*100:.1f}% ثقة", expanded=True):
                        st.progress(confidence)
                        st.markdown(f"**الوصف:** {description}")
                        st.markdown(f"**العوامل المطابقة:** {matched}/{total}")
                        st.markdown(f"**القاعدة المنطقية:** `{fol_expr}`")
                        st.markdown("**مستوفاة من خلال:**")
                        for factor in matched_factors:
                            st.markdown(f"- `{factor} = True`")

elif page == "🧮 التعبيرات المنطقية":
    st.header("🧮 تعبيرات المنطق من الدرجة الأولى")
    st.markdown("هذه هي القواعد المنطقية الرسمية المستخدمة للتوصيات.")
    
    all_rules = BUILT_IN_RULES + st.session_state.custom_rules
    
    # Group by type
    diet_rules = [r for r in all_rules if r.get("type") == "diet"]
    exercise_rules = [r for r in all_rules if r.get("type") == "exercise"]
    lifestyle_rules = [r for r in all_rules if r.get("type") == "lifestyle"]
    
    if diet_rules:
        st.subheader("🥗 قواعد الأنظمة الغذائية")
        for rule in diet_rules:
            with st.expander(rule["name"]):
                expr, readable = build_fol_expression(rule)
                st.markdown(f"**يتطلب على الأقل {rule['min_conditions']} من {len(rule['conditions'])} عوامل.**")
                st.markdown("**تعبير SymPy (CNF):**")
                st.code(str(to_cnf(expr)), language="python")
                st.markdown("**صيغة قابلة للقراءة:**")
                st.code(readable, language="text")
    
    if exercise_rules:
        st.subheader("🏃 قواعد أنظمة التمارين")
        for rule in exercise_rules:
            with st.expander(rule["name"]):
                expr, readable = build_fol_expression(rule)
                st.markdown(f"**يتطلب على الأقل {rule['min_conditions']} من {len(rule['conditions'])} عوامل.**")
                st.markdown("**تعبير SymPy (CNF):**")
                st.code(str(to_cnf(expr)), language="python")
                st.markdown("**صيغة قابلة للقراءة:**")
                st.code(readable, language="text")
    
    if lifestyle_rules:
        st.subheader("🌟 قواعد أنماط الحياة")
        for rule in lifestyle_rules:
            with st.expander(rule["name"]):
                expr, readable = build_fol_expression(rule)
                st.markdown(f"**يتطلب على الأقل {rule['min_conditions']} من {len(rule['conditions'])} عوامل.**")
                st.markdown("**تعبير SymPy (CNF):**")
                st.code(str(to_cnf(expr)), language="python")
                st.markdown("**صيغة قابلة للقراءة:**")
                st.code(readable, language="text")

elif page == "➕ إضافة قاعدة مخصصة":
    st.header("➕ إضافة قاعدة توصية مخصصة")
    with st.form("custom_rule_form"):
        rule_name = st.text_input("اسم القاعدة *")
        
        rule_type = st.selectbox("نوع القاعدة *", ["diet", "exercise", "lifestyle"])
        
        selected_factors = st.multiselect(
            "اختر العوامل *",
            options=list(HEALTH_NAMES.keys()),
            format_func=lambda x: HEALTH_NAMES[x]
        )
        
        min_conditions = st.number_input(
            "الحد الأدنى من العوامل المطلوبة *",
            min_value=1,
            max_value=len(selected_factors) if selected_factors else 1,
            value=1
        )
        
        confidence = st.slider("الثقة الأساسية *", 0.0, 1.0, 0.75)
        
        description = st.text_area("الوصف *")
        
        if st.form_submit_button("إضافة القاعدة"):
            if rule_name and selected_factors and min_conditions and description:
                new_rule = {
                    "name": rule_name,
                    "type": rule_type,
                    "conditions": selected_factors,
                    "min_conditions": min_conditions,
                    "confidence": confidence,
                    "description": description
                }
                st.session_state.custom_rules.append(new_rule)
                st.success(f"تم إضافة القاعدة '{rule_name}'!")
            else:
                st.error("يرجى ملء جميع الحقول المطلوبة.")

elif page == "🔄 إعادة تعيين":
    st.header("🔄 إعادة تعيين الجلسة")
    st.warning("سيؤدي هذا إلى مسح قاعدة المعرفة وإعادة تعيين التقييم.")
    if st.button("تأكيد إعادة التعيين", type="primary"):
        st.session_state.knowledge_base = {}
        st.success("تم إعادة تعيين الجلسة.")
        time.sleep(1)
        st.rerun()

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #626C71; font-size: 12px;'>"
    "مستشار النظام الصحي v1.0 | مشروع تعليمي باستخدام First Order Logic"
    "</div>",
    unsafe_allow_html=True
)
