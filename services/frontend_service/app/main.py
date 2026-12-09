import streamlit as st
import httpx

st.set_page_config(page_title="Wood AI CRM", page_icon="🪵", layout="wide")

GATEWAY_URL = "http://gateway_service:8000"

# --- ШАГ 1: ЛЕВАЯ ВЕРТИКАЛЬНАЯ ШТОРКА (НАВИГАЦИЯ БИТРИКС-СТИЛЬ) ---
with st.sidebar:
    st.title("🪵 Дерево Кавказа")
    st.subheader("Навигация")
    page = st.radio(
        "Перейти в раздел:",
        ["👥 # Клиенты и Сделки", "🤖 AI-Генератор постов"],
        label_visibility="collapsed"
    )
    st.markdown("---")
    st.caption("Wood CRM v1.2 | Powered by Gemini")

# Чистим строку навигации от эмодзи для условий
clean_page = page.replace("👥 ", "").strip()

# --- РАЗДЕЛ 1: КЛИЕНТЫ И СДЕЛКИ ---
if clean_page == "# Клиенты и Сделки":
    st.title("👥 Управление клиентами и сделками")
    
    st.markdown("### 🗂 Фильтры базы")
    f_col1, f_col2, f_col3 = st.columns(3)
    
    with f_col1:
        filter_ai = st.selectbox(
            "Контроль ИИ:",
            ["Все лиды", "Только вызов менеджера 🚨", "Только ИИ (Автоматические) 🤖"],
            key="filter_ai_box"
        )
    with f_col2:
        filter_platforms = st.multiselect(
            "Источники трафика:", 
            ["Все", "AVITO", "TELEGRAM", "WHATSAPP", "VK"],
            default=["Все"],
            key="filter_platform_box"
        )
    with f_col3:
        order_stages = [
            "Все", "Уточнение ТЗ", "Расчет цены (У менеджера)", "Согласование / Думает",
            "Потерялся (Забыл ответить)", "Отказ", "Готов купить / Предоплата", 
            "В цеху / Производство", "Сделка закрыта"
        ]
        filter_statuses = st.multiselect(
            "Стадия заказа:",
            order_stages,
            default=["Все"],
            key="filter_status_box"
        )

    st.markdown("---")

    try:
        params = {"needs_manager": filter_ai}
        if filter_platforms:
            params["platforms"] = filter_platforms
        if filter_statuses:
            params["statuses"] = filter_statuses
            
        clients_res = httpx.get(f"{GATEWAY_URL}/customers/list", params=params)
        active_clients = clients_res.json().get("customers", []) if clients_res.status_code == 200 else []
    except Exception:
        active_clients = []

    if "selected_client_id" not in st.session_state:
        st.session_state.selected_client_id = None

    main_col, details_col = st.columns([1.2, 1.8])

    with main_col:
        st.markdown("### 📋 Список лидов")
        if not active_clients:
            st.info("По данным фильтрам клиенты не найдены.")
        else:
            for c in active_clients:
                badge = "🚨 ТРЕБУЕТСЯ ЧЕЛОВЕК" if c['needs_manager'] else "🤖 ИИ ведет диалог"
                bg_color = "#FFECEC" if c['needs_manager'] else "#F0F2F6"
                
                with st.container():
                    st.markdown(
                        f"""
                        <div style="background-color: {bg_color}; padding: 12px; border-radius: 8px; margin-bottom: 10px; border-left: 5px solid {'#FF4B4B' if c['needs_manager'] else '#29B5E8'}">
                            <strong>{c['username']}</strong> [{c['platform']}]<br>
                            <small>Статус: {c['status']} | Статус ИИ: {badge}</small>
                        </div>
                        """, 
                        unsafe_allow_html=True
                    )
                    if st.button(f"Открыть чат с {c['username']}", key=f"open_{c['customer_id']}", use_container_width=True):
                        st.session_state.selected_client_id = c['customer_id']
                        st.rerun()

    with details_col:
        if st.session_state.selected_client_id is None:
            st.markdown("<div style='text-align: center; margin-top: 100px; color: gray;'>Выберите клиента слева, чтобы открыть историю сообщений и ИИ-ассистента</div>", unsafe_allow_html=True)
        else:
            sel_id = st.session_state.selected_client_id
            
            curr_client = next((c for c in active_clients if c['customer_id'] == sel_id), None)
            curr_status = curr_client.get("status", "Уточнение ТЗ") if curr_client else "Уточнение ТЗ"
            
            st.subheader(f"💬 Карточка и переписка (ID: {sel_id})")
            
            ctrl1, ctrl2 = st.columns(2)
            with ctrl1:
                new_stage = st.selectbox("Изменить стадию воронки:", order_stages[1:], index=order_stages.index(curr_status)-1 if curr_status in order_stages else 0, key=f"stage_sel_{sel_id}")
                if st.button("💾 Сохранить стадию", key=f"save_stage_btn_{sel_id}", use_container_width=True):
                    httpx.post(f"{GATEWAY_URL}/customers/{sel_id}/update-status", params={"status": new_stage})
                    st.toast(f"Стадия изменена на: {new_stage}")
                    st.rerun()
            with ctrl2:
                st.write("Экспресс-перенос платформы:")
                # ✅ ИСПРАВЛЕНО: Вместо вложенных колонок делаем две независимые крупные кнопки на ширину контейнера
                if st.button("🟢 Перевести в WhatsApp", key=f"w_mov_{sel_id}", use_container_width=True):
                    httpx.post(f"{GATEWAY_URL}/customers/{sel_id}/update-platform", params={"platform": "whatsapp"})
                    st.toast("Переведен в WhatsApp")
                    st.rerun()
                if st.button("🔵 Перевести в Telegram", key=f"t_mov_{sel_id}", use_container_width=True):
                    httpx.post(f"{GATEWAY_URL}/customers/{sel_id}/update-platform", params={"platform": "telegram"})
                    st.toast("Переведен в Telegram")
                    st.rerun()

            st.markdown("---")
            
            chat_box, ai_box = st.columns([1.8, 1.2])
            
            with chat_box:
                st.markdown("**📜 Лента сообщений:**")
                if st.button("🔄 Обновить историю", key=f"refresh_chat_{sel_id}", use_container_width=True):
                    st.rerun()
                try:
                    response = httpx.get(f"{GATEWAY_URL}/customers/{sel_id}/timeline")
                    if response.status_code == 200:
                        messages = response.json().get("timeline", [])
                        for msg in messages:
                            if msg["is_incoming"]:
                                st.chat_message("user").write(f"**Клиент:** {msg['text']}")
                            else:
                                st.chat_message("assistant").write(f"**Вы:** {msg['text']}")
                except Exception as e:
                    st.error(f"Ошибка загрузки истории: {e}")

            with ai_box:
                st.markdown("**🤖 Рекомендация ИИ:**")
                suggest_btn = st.button("🧠 Сгенерировать автоответ", type="primary", use_container_width=True, key=f"ai_btn_{sel_id}")
                
                if suggest_btn:
                    with st.spinner("Gemini думает..."):
                        try:
                            res = httpx.post(f"{GATEWAY_URL}/customers/{sel_id}/suggest-reply", timeout=60.0)
                            if res.status_code == 200:
                                data = res.json()
                                reply_text = data.get("reply_text", "")
                                needs_manager = data.get("needs_manager", False)
                                
                                if needs_manager:
                                    st.error("🚨 МЕНЕДЖЕР, ЗАБЕРИТЕ КЛИЕНТА!")
                                else:
                                    st.success("🤖 Диалог под контролем ИИ.")
                                    
                                st.text_area("Скопируйте ответ:", value=reply_text, height=220, key=f"text_area_{sel_id}")
                        except Exception as e:
                            st.error(f"Ошибка связи: {e}")

# --- РАЗДЕЛ 2: AI-ГЕНЕРАТОР ПОСТОВ ---
elif clean_page == "🤖 AI-Генератор постов":
    st.title("🤖 Генератор продающих постов под соцсети")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 📝 Параметры изделия")
        product_name = st.text_input("Название изделия (например: Журнальный столик, Стул):", value="Обеденный стол из карагача")
        wood_type = st.text_input("Порода древесины / Материалы:", value="Массив карагача, эпоксидная смола")
        platform = st.selectbox("Платформа публикации:", ["VK", "Telegram", "Instagram / Instagram Stories"])
        features_input = st.text_area("Уникальные фишки изделия (через запятую):", value="Живой край (Live edge), матовое защитное масло, черное подстолье в стиле лофт")
        
        generate_btn = st.button("✨ Сгенерировать пост", type="primary", use_container_width=True)

    with col2:
        st.markdown(f"**📊 Предпросмотр карточки лида:**")
        st.markdown(
            """
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; background-color: #F0F2F6; padding: 12px; border-radius: 8px;">
                <b style="font-size: 16px;">👤 Дмитрий</b>
                <span style="background-color: #ecfdf5; color: #065f46; padding: 2px 8px; border-radius: 12px; font-size: 12px; font-weight: bold;">AVITO TRAFFIC</span>
            </div>
            """, 
            unsafe_allow_html=True
        )
        
        st.markdown(f"**📝 Готовый текст для публикации:**")
        if generate_btn:
            features_list = [f.strip() for f in features_input.split(",") if f.strip()]
            with st.spinner("Gemini пишет сочный текст..."):
                try:
                    payload = {
                        "product_name": product_name, 
                        "wood_type": wood_type, 
                        "platform": platform, 
                        "features": features_list
                    }
                    response = httpx.post(f"{GATEWAY_URL}/customers/generate-post", json=payload, timeout=60.0)
                    if response.status_code == 200:
                        data = response.json()
                        final_text = f"{data.get('title', '')}\n\n{data.get('body', '')}\n\n{data.get('cta', '')}"
                        st.text_area("Текст поста:", value=final_text, height=400, key="res_post_area")
                    else:
                        st.error(f"Ошибка шлюза: {response.status_code} - {response.text}")
                except Exception as e:
                    st.error(f"Ошибка бэкенда: {e}")