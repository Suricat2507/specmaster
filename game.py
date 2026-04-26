import streamlit as st
import pandas as pd
import random
import os
import zipfile
import kagglehub
from PIL import Image
import shutil
import ast
import re
import time

st.set_page_config(page_title="SpecMaster", page_icon="🚗", layout="wide")

# --- АДАПТИВНЫЙ ДИЗАЙН ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    * { font-family: 'Inter', sans-serif; }
    
    .stApp {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    }
    
    .glass-card {
        background: rgba(255, 255, 255, 0.08);
        backdrop-filter: blur(10px);
        border-radius: 16px;
        padding: 16px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        margin-bottom: 12px;
    }
    
    .car-title {
        font-size: clamp(1.4em, 5vw, 1.8em);
        font-weight: 700;
        background: linear-gradient(135deg, #e94560 0%, #533483 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 4px;
    }
    
    .car-year {
        font-size: clamp(0.85em, 3vw, 1em);
        color: rgba(255, 255, 255, 0.5);
        margin-bottom: 12px;
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #e94560 0%, #533483 100%);
        color: white;
        border: none;
        padding: 10px 16px;
        font-size: clamp(13px, 4vw, 15px);
        font-weight: 500;
        border-radius: 30px;
    }
    
    .stSelectbox > div > div, .stTextInput > div > div > input {
        background: rgba(255, 255, 255, 0.05) !important;
        border: 1px solid rgba(255, 255, 255, 0.15) !important;
        border-radius: 10px !important;
        color: white !important;
        font-size: 13px !important;
    }
    
    p, label {
        color: rgba(255, 255, 255, 0.75) !important;
        font-size: clamp(12px, 3.5vw, 14px) !important;
    }
    
    .success-message {
        background: linear-gradient(135deg, #00b894 0%, #55efc4 100%);
        padding: 10px 14px;
        border-radius: 10px;
        color: white;
        font-size: 13px;
        margin: 8px 0;
    }
    
    .error-message {
        background: linear-gradient(135deg, #d63031 0%, #ff7675 100%);
        padding: 10px 14px;
        border-radius: 10px;
        color: white;
        font-size: 13px;
        margin: 8px 0;
    }
    
    .fact-box {
        background: linear-gradient(135deg, #6c5ce7 0%, #a29bfe 100%);
        padding: 10px 14px;
        border-radius: 10px;
        color: white;
        font-size: 12px;
        margin: 12px 0;
    }
    
    .timer-box {
        background: rgba(233, 69, 96, 0.2);
        padding: 6px 14px;
        border-radius: 30px;
        display: inline-block;
        border: 1px solid rgba(233, 69, 96, 0.4);
        margin-bottom: 10px;
    }
    
    .timer-text {
        font-size: clamp(1.1em, 4vw, 1.3em);
        font-weight: 600;
        color: #e94560;
    }
    
    section[data-testid="stSidebar"] {
        background: rgba(26, 26, 46, 0.95);
    }
    
    .photo-counter {
        text-align: center;
        color: white;
        font-size: 13px;
        margin: 8px 0;
    }
</style>
""", unsafe_allow_html=True)

# --- БАЗА ФАКТОВ ---
CAR_FACTS = {
    'default': [
        "Первый автомобиль создан Карлом Бенцем в 1886 году.",
        "Bugatti Chiron Super Sport — самая быстрая серийная машина (490 км/ч).",
        "Toyota Corolla — самая продаваемая машина в истории (50+ млн).",
    ],
    'Ferrari': ["Логотип Ferrari — гарцующая лошадь.", "Все Ferrari собираются вручную в Маранелло."],
    'Lamborghini': ["Lamborghini начинал с производства тракторов."],
    'Porsche': ["Более 70% всех Porsche до сих пор на ходу."],
    'BMW': ["BMW начинала как производитель авиадвигателей."],
    'Tesla': ["Model Y — самый продаваемый авто в мире 2023."],
}

def get_car_fact(brand):
    brand_facts = CAR_FACTS.get(brand, [])
    if brand_facts:
        return random.choice(brand_facts)
    return random.choice(CAR_FACTS['default'])

# --- НАСТРОЙКИ ---
LOCAL_DIR = "car_models_3778"

# --- СКАЧИВАНИЕ ДАТАСЕТА ---
@st.cache_data
def download_dataset():
    if not os.path.exists(LOCAL_DIR):
        with st.spinner("📥 Первый запуск: скачиваем базу данных (~1.2 ГБ). Подождите 5-10 минут..."):
            try:
                path = kagglehub.dataset_download("eimadevyni/car-model-variants-and-images-dataset")
                shutil.copytree(path, LOCAL_DIR)
            except Exception as e:
                st.error(f"Ошибка скачивания: {e}")
                st.stop()
    return LOCAL_DIR

# --- ФУНКЦИИ ПЕРЕВОДА ---
def translate_fuel(val):
    val = str(val).lower()
    if 'gasoline' in val or 'petrol' in val: return 'бензин'
    if 'diesel' in val: return 'дизель'
    if 'hybrid' in val: return 'гибрид'
    if 'electric' in val: return 'электро'
    return val

def translate_transmission(val):
    val = str(val).lower()
    if 'manual' in val: return 'механика'
    if 'automatic' in val: return 'автомат'
    if 'cvt' in val or 'variator' in val: return 'вариатор'
    if 'robot' in val: return 'робот'
    return val

def translate_drive(val):
    val = str(val).lower()
    if 'front' in val: return 'передний'
    if 'rear' in val: return 'задний'
    if 'all' in val or '4wd' in val or 'awd' in val: return 'полный'
    return val

def extract_power_hp(power_str):
    if pd.isna(power_str): return None
    s = str(power_str)
    match = re.search(r'(\d+\.?\d*)\s*HP', s, re.IGNORECASE)
    if match: return float(match.group(1))
    match = re.search(r'(\d+\.?\d*)', s)
    if match: return float(match.group(1))
    return None

def extract_displacement_cc(disp_str):
    if pd.isna(disp_str): return None
    s = str(disp_str)
    match = re.search(r'(\d+\.?\d*)\s*cm3', s, re.IGNORECASE)
    if match: return float(match.group(1))
    try: return float(s)
    except: return None

def extract_year_from_folder_name(folder_name):
    match = re.search(r'_(\d{4})(\d{4})$', folder_name)
    if match: return int(match.group(1))
    match = re.search(r'_(\d{4})$', folder_name)
    if match: return int(match.group(1))
    return None

# --- ЗАГРУЗКА ДАННЫХ ---
download_dataset()

@st.cache_data
def load_data():
    csv_path = None
    for root, dirs, files in os.walk(LOCAL_DIR):
        for f in files:
            if f.endswith('.csv'):
                csv_path = os.path.join(root, f)
                break
        if csv_path:
            break
    
    if not csv_path:
        st.error("❌ CSV не найден")
        st.stop()
    
    df = pd.read_csv(csv_path)
    
    required = ['brand', 'model', 'fuel', 'gearbox', 'drive_type', 'dir_path', 'image_file_names']
    if any(r not in df.columns for r in required):
        st.error("❌ Отсутствуют нужные колонки")
        st.stop()

    has_power = 'power' in df.columns
    has_displacement = 'displacement' in df.columns

    cars = []
    for _, row in df.iterrows():
        if pd.isna(row['image_file_names']) or pd.isna(row['dir_path']): continue
        if pd.isna(row['fuel']) or pd.isna(row['gearbox']) or pd.isna(row['drive_type']): continue

        csv_year = None
        if 'from_year' in df.columns and not pd.isna(row['from_year']):
            csv_year = int(row['from_year'])

        try:
            image_list = ast.literal_eval(row['image_file_names'])
            if not image_list: continue
        except: continue

        power_hp = extract_power_hp(row['power']) if has_power else None
        displacement_cc = extract_displacement_cc(row['displacement']) if has_displacement else None

        model_clean = str(row['model'])
        brand = str(row['brand'])
        if model_clean.upper().startswith(brand.upper()):
            model_clean = model_clean[len(brand):].strip()
        
        cars.append({
            'id': f"{brand}_{model_clean}_{csv_year}",
            'brand': brand,
            'model': model_clean,
            'display_name': f"{brand} {model_clean}".strip(),
            'csv_year': csv_year,
            'fuel': translate_fuel(row['fuel']),
            'gearbox': translate_transmission(row['gearbox']),
            'drive_type': translate_drive(row['drive_type']),
            'power': power_hp,
            'displacement_cc': displacement_cc,
            'dir_path': row['dir_path'],
            'image_list': image_list
        })
    return cars, has_power, has_displacement

cars_data, has_power, has_displacement = load_data()
if not cars_data:
    st.error("❌ Нет данных")
    st.stop()

brands_dict = {}
for car in cars_data:
    brand = car['brand']
    model = car['model']
    year = car['csv_year']
    if brand not in brands_dict: brands_dict[brand] = {}
    if model not in brands_dict[brand]: brands_dict[brand][model] = set()
    if year: brands_dict[brand][model].add(year)

for brand in brands_dict:
    for model in brands_dict[brand]:
        brands_dict[brand][model] = sorted(list(brands_dict[brand][model]))

ALL_BRANDS = sorted(brands_dict.keys())
TOTAL_CARS = len(set(car['id'] for car in cars_data))

IMAGES_BASE_DIR = None
for subdir in ['test', 'train', 'data_full']:
    path = os.path.join(LOCAL_DIR, subdir)
    if os.path.exists(path):
        IMAGES_BASE_DIR = path
        break

if not IMAGES_BASE_DIR:
    st.error("❌ Папка с фото не найдена")
    st.stop()

def find_car_images_and_year(car_info):
    brand = car_info['brand'].upper()
    model = car_info['model'].upper()
    year = car_info['csv_year']
    brand_fmt = brand.replace(' ', '_')
    model_fmt = model.replace(' ', '_')
    
    for root, dirs, files in os.walk(IMAGES_BASE_DIR):
        for d in dirs:
            d_upper = d.upper()
            if (brand_fmt in d_upper or brand in d_upper) and (model_fmt in d_upper or model in d_upper):
                if year and str(year) in d_upper:
                    folder = os.path.join(root, d)
                    images = [os.path.join(folder, f) for f in os.listdir(folder) 
                             if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                    if images:
                        extracted_year = extract_year_from_folder_name(d)
                        return images, extracted_year if extracted_year else year
        
        for d in dirs:
            d_upper = d.upper()
            if (brand_fmt in d_upper or brand in d_upper) and (model_fmt in d_upper or model in d_upper):
                folder = os.path.join(root, d)
                images = [os.path.join(folder, f) for f in os.listdir(folder) 
                         if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                if images:
                    extracted_year = extract_year_from_folder_name(d)
                    return images, extracted_year if extracted_year else year
    
    return [], year

def get_car_answers(car_info):
    ans = {'fuel': car_info['fuel'], 'gearbox': car_info['gearbox'], 'drive_type': car_info['drive_type']}
    if car_info['power'] is not None: ans['power'] = car_info['power']
    if car_info['displacement_cc'] is not None: ans['displacement_l'] = car_info['displacement_cc'] / 1000.0
    return ans

def filter_by_level(cars, level):
    if level == 1:
        return [c for c in cars if c['fuel'] in ['бензин', 'дизель'] 
                and c['drive_type'] in ['передний', 'задний'] 
                and c['gearbox'] in ['механика', 'автомат']]
    elif level == 2:
        return [c for c in cars if c['fuel'] in ['бензин', 'дизель', 'гибрид'] 
                and c['gearbox'] in ['механика', 'автомат', 'робот', 'вариатор']]
    elif level == 3:
        return [c for c in cars if c['power'] is not None and c['displacement_cc'] is not None]
    return cars

# --- ИНИЦИАЛИЗАЦИЯ ---
if 'level_score' not in st.session_state: st.session_state.level_score = 0
if 'current_level' not in st.session_state: st.session_state.current_level = 1
if 'search_mode' not in st.session_state: st.session_state.search_mode = 'random'
if 'selected_car_for_search' not in st.session_state: st.session_state.selected_car_for_search = None
if 'completed_cars' not in st.session_state: st.session_state.completed_cars = set()
if 'timer_enabled' not in st.session_state: st.session_state.timer_enabled = False
if 'timer_start' not in st.session_state: st.session_state.timer_start = None
if 'timer_duration' not in st.session_state: st.session_state.timer_duration = 30
if 'game_state' not in st.session_state: st.session_state.game_state = 'playing'
if 'car_loaded' not in st.session_state: st.session_state.car_loaded = False

# --- ЗАГОЛОВОК ---
st.markdown('<h1 style="text-align: center;">🚗 SpecMaster</h1>', unsafe_allow_html=True)
st.markdown('<p style="text-align: center; color: rgba(255,255,255,0.4); margin-bottom: 15px;">Угадай характеристики</p>', unsafe_allow_html=True)

# --- САЙДБАР ---
with st.sidebar:
    st.markdown('### ⚙️ Настройки')
    
    level = st.selectbox("Уровень", [1, 2, 3, 4], 
                        format_func=lambda x: ["Новичок", "Любитель", "Эксперт", "Безумный"][x-1],
                        key="level_select")
    
    timer_enabled = st.checkbox("⏱️ Режим 30 сек", key="timer_checkbox")
    if timer_enabled != st.session_state.timer_enabled:
        st.session_state.timer_enabled = timer_enabled
        if timer_enabled and st.session_state.car_loaded:
            st.session_state.timer_start = time.time()
    
    st.divider()
    
    search_brand = st.selectbox("Марка", ["Любая"] + ALL_BRANDS, key="brand_select")
    search_model = "Любая"
    search_year = "Любой"
    
    if search_brand != "Любая":
        models = sorted(brands_dict[search_brand].keys())
        search_model = st.selectbox("Модель", ["Любая"] + models, key="model_select")
        if search_model != "Любая":
            years = brands_dict[search_brand][search_model]
            if years: search_year = st.selectbox("Год", ["Любой"] + years, key="year_select")
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔍", use_container_width=True, key="search_btn"):
            if search_brand == "Любая":
                st.session_state.search_mode = 'random'
            elif search_model == "Любая":
                st.session_state.search_mode = 'brand'
                st.session_state.selected_car_for_search = search_brand
            elif search_year == "Любой":
                st.session_state.search_mode = 'model'
                st.session_state.selected_car_for_search = (search_brand, search_model)
            else:
                st.session_state.search_mode = 'exact'
                st.session_state.selected_car_for_search = (search_brand, search_model, search_year)
            st.session_state.game_state = 'playing'
            st.session_state.answered = False
            st.session_state.car = None
            st.session_state.car_loaded = False
            st.rerun()
    with c2:
        if st.button("🎲", use_container_width=True, key="random_btn"):
            st.session_state.search_mode = 'random'
            st.session_state.game_state = 'playing'
            st.session_state.answered = False
            st.session_state.car = None
            st.session_state.car_loaded = False
            st.rerun()
    
    st.divider()
    
    if st.session_state.current_level != level:
        st.session_state.current_level = level
        st.session_state.level_score = 0
    
    completed = len(st.session_state.completed_cars)
    progress = completed / TOTAL_CARS if TOTAL_CARS > 0 else 0
    st.progress(progress)
    st.markdown(f'**{completed}** / {TOTAL_CARS}')
    st.metric("🏆 Уровень", f"{st.session_state.level_score}/3")

# --- ЗАГРУЗКА АВТО ---
if 'car' not in st.session_state or st.session_state.car is None:
    level_cars = filter_by_level(cars_data, st.session_state.current_level)
    if not level_cars:
        st.error("Нет авто для уровня")
        st.stop()
    
    if st.session_state.search_mode == 'brand':
        level_cars = [c for c in level_cars if c['brand'] == st.session_state.selected_car_for_search]
    elif st.session_state.search_mode == 'model':
        b, m = st.session_state.selected_car_for_search
        level_cars = [c for c in level_cars if c['brand'] == b and c['model'] == m]
    elif st.session_state.search_mode == 'exact':
        b, m, y = st.session_state.selected_car_for_search
        level_cars = [c for c in level_cars if c['brand'] == b and c['model'] == m and c['csv_year'] == y]
    
    if not level_cars:
        st.error("Нет подходящих авто")
        st.stop()
    
    selected = random.choice(level_cars)
    images, year = find_car_images_and_year(selected)
    selected['year'] = year
    
    st.session_state.car = selected
    st.session_state.answers = get_car_answers(selected)
    st.session_state.images = images
    st.session_state.image_index = 0
    st.session_state.car_fact = get_car_fact(selected['brand'])
    st.session_state.car_loaded = True
    st.session_state.game_state = 'playing'
    if st.session_state.timer_enabled:
        st.session_state.timer_start = time.time()
    st.rerun()

car = st.session_state.car

# --- ПРОВЕРКА ТАЙМЕРА ---
if (st.session_state.timer_enabled and 
    st.session_state.game_state == 'playing' and 
    st.session_state.timer_start is not None):
    
    elapsed = time.time() - st.session_state.timer_start
    remaining = max(0, st.session_state.timer_duration - elapsed)
    
    if remaining == 0:
        st.session_state.game_state = 'timeout'
        st.session_state.answered = True
        st.session_state.user_answers = {'fuel': '', 'gearbox': '', 'drive_type': ''}
        st.session_state.completed_cars.add(car['id'])
        st.rerun()
    
    mins, secs = int(remaining // 60), int(remaining % 60)
    st.markdown(f'<div class="timer-box"><span class="timer-text">⏱️ {mins:02d}:{secs:02d}</span></div>', unsafe_allow_html=True)

# --- ОСНОВНОЙ КОНТЕНТ ---
col1, col2 = st.columns([1, 1])

with col1:
    st.markdown(f'<div class="glass-card">', unsafe_allow_html=True)
    st.markdown(f'<div class="car-title">{car["display_name"]}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="car-year">{car["year"] if car["year"] else ""}</div>', unsafe_allow_html=True)
    
    images = st.session_state.get('images', [])
    if images:
        total = len(images)
        idx = st.session_state.get('image_index', 0)
        
        st.image(images[idx], use_container_width=True)
        
        c1, c2, c3 = st.columns([1, 1, 1])
        with c1:
            if st.button("◀", disabled=(idx == 0), key="prev_btn", use_container_width=True):
                st.session_state.image_index = max(0, idx - 1)
                st.rerun()
        with c2:
            st.markdown(f'<p class="photo-counter">{idx+1} / {total}</p>', unsafe_allow_html=True)
        with c3:
            if st.button("▶", disabled=(idx == total - 1), key="next_btn", use_container_width=True):
                st.session_state.image_index = min(total - 1, idx + 1)
                st.rerun()
    else:
        st.warning("😕 Нет фото")
    st.markdown('</div>', unsafe_allow_html=True)

with col2:
    st.markdown(f'<div class="glass-card">', unsafe_allow_html=True)
    st.markdown('<h3>🎯 Характеристики</h3>', unsafe_allow_html=True)
    
    if st.session_state.game_state == 'playing':
        with st.form(key='guess_form'):
            user_fuel = st.selectbox("Топливо", ["", "бензин", "дизель", "гибрид", "электро"], 
                                     format_func=lambda x: "—" if x == "" else x)
            user_gearbox = st.selectbox("Коробка", ["", "механика", "автомат", "робот", "вариатор"],
                                        format_func=lambda x: "—" if x == "" else x)
            user_drive = st.selectbox("Привод", ["", "передний", "задний", "полный"],
                                      format_func=lambda x: "—" if x == "" else x)
            
            user_power, user_displ = None, None
            if st.session_state.current_level >= 3:
                if car.get('power'): user_power = st.text_input("Мощность (л.с.)", placeholder="150")
                if car.get('displacement_cc'): user_displ = st.text_input("Объём (л)", placeholder="2.0")
            
            if st.form_submit_button("✅ Проверить", use_container_width=True):
                st.session_state.user_answers = {
                    'fuel': user_fuel, 'gearbox': user_gearbox, 'drive_type': user_drive
                }
                if car.get('power'): st.session_state.user_answers['power'] = user_power.strip() if user_power else None
                if car.get('displacement_cc'): st.session_state.user_answers['displacement'] = user_displ.strip() if user_displ else None
                st.session_state.game_state = 'answered'
                st.session_state.completed_cars.add(car['id'])
                st.rerun()
    else:
        answers = st.session_state.answers
        user = st.session_state.get('user_answers', {})
        score = 0
        total = 3 + (2 if st.session_state.current_level >= 3 else 0)
        
        if st.session_state.game_state == 'timeout':
            st.markdown('<div class="error-message">⏰ Время вышло!</div>', unsafe_allow_html=True)
        
        for p, u, c in [("Топливо", user.get('fuel'), answers['fuel']),
                        ("Коробка", user.get('gearbox'), answers['gearbox']),
                        ("Привод", user.get('drive_type'), answers['drive_type'])]:
            if u == c:
                st.markdown(f'<div class="success-message">✅ {p}: {c}</div>', unsafe_allow_html=True)
                score += 1
            else:
                st.markdown(f'<div class="error-message">❌ {p}: {c}</div>', unsafe_allow_html=True)
        
        if st.session_state.current_level >= 3 and st.session_state.game_state != 'timeout':
            if 'power' in answers and answers['power']:
                correct = answers['power']
                try: user_val = float(user.get('power', 0)) if user.get('power') else None
                except: user_val = None
                if user_val:
                    diff = abs(user_val - correct) / correct
                    progress = min(1.0, max(0.0, 1.0 - diff))
                    st.progress(progress)
                    tol = 0.10 if st.session_state.current_level == 3 else 0.0
                    if diff <= tol:
                        st.markdown(f'<div class="success-message">✅ Мощность: {correct:.0f} л.с.</div>', unsafe_allow_html=True)
                        score += 1
                    else:
                        st.markdown(f'<div class="error-message">❌ Мощность: {correct:.0f} л.с.</div>', unsafe_allow_html=True)
            
            if 'displacement_l' in answers and answers['displacement_l']:
                correct = answers['displacement_l']
                try: user_val = float(user.get('displacement', 0)) if user.get('displacement') else None
                except: user_val = None
                if user_val:
                    diff = abs(user_val - correct) / correct
                    progress = min(1.0, max(0.0, 1.0 - diff))
                    st.progress(progress)
                    tol = 0.05 if st.session_state.current_level == 3 else 0.0
                    if diff <= tol:
                        st.markdown(f'<div class="success-message">✅ Объём: {correct:.1f} л</div>', unsafe_allow_html=True)
                        score += 1
                    else:
                        st.markdown(f'<div class="error-message">❌ Объём: {correct:.1f} л</div>', unsafe_allow_html=True)
        
        st.markdown(f'<h2 style="text-align: center;">🏆 {score}/{total}</h2>', unsafe_allow_html=True)
        st.markdown(f'<div class="fact-box">💡 {st.session_state.car_fact}</div>', unsafe_allow_html=True)
        
        if score == total and st.session_state.game_state != 'timeout':
            st.session_state.level_score = min(3, st.session_state.level_score + 1)
            st.balloons()
        
        if st.button("➡️ Далее", use_container_width=True, key="next_car_btn"):
            st.session_state.game_state = 'playing'
            st.session_state.answered = False
            st.session_state.car = None
            st.session_state.car_loaded = False
            st.rerun()
    
    st.markdown('</div>', unsafe_allow_html=True)

# --- АВТООБНОВЛЕНИЕ ТАЙМЕРА ---
if (st.session_state.timer_enabled and 
    st.session_state.game_state == 'playing' and 
    st.session_state.get('car_loaded', False) and
    st.session_state.timer_start is not None):
    time.sleep(0.3)
    st.rerun()