# app.py
import streamlit as st
import sys
import io
from tools import calculate_chart_detailed  # 우리가 만든 계산기
from openai import OpenAI
import datetime

# --- [1] 웹사이트 설정 (디자인) ---
st.set_page_config(page_title="고전 점성술사", page_icon="🔮")

# 스타일 꾸미기 (다크 모드, 보라색 포인트)
st.markdown("""
<style>
    .stApp {
        background-color: #0E1117;
        color: #FAFAFA;
    }
    .stButton>button {
        background-color: #7048E8;
        color: white;
        border-radius: 20px;
        width: 100%;
    }
    .disclaimer {
        font-size: 0.8em;
        color: #888;
        margin-top: 50px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# --- [2] 사이드바: API 키 입력 & 설명 ---
with st.sidebar:
    st.header("🔮 설정")
    api_key = st.text_input("OpenAI API Key를 입력하세요", type="password")
    st.info("이 앱은 17세기 고전 점성학 알고리즘을 사용합니다.")
    st.warning("※ 엔터테인먼트 목적입니다. 의학/법률 조언이 아닙니다.")

# --- [3] 메인 화면: 입력 받기 ---
st.title("🌌 고전 점성술: 운명의 해답")
st.markdown("### 당신의 고민을 17세기 정통 기법으로 분석합니다.")

col1, col2 = st.columns(2)
with col1:
    birth_date = st.date_input("생년월일", min_value=datetime.date(1950, 1, 1))
    birth_time = st.time_input("태어난 시간")
with col2:
    city = st.text_input("태어난 도시 (예: Seoul)", value="Seoul")
    
user_question = st.text_area("무엇이 궁금한가요? (예: 지금 이직해도 될까요?)")

# --- [4] 실행 버튼 & AI 분석 ---
if st.button("운명 확인하기 (결과 보기)"):
    if not api_key:
        st.error("좌측 사이드바에 OpenAI API Key를 먼저 입력해주세요.")
    else:
        with st.spinner("별들의 위치를 계산하고 고전 문헌을 조회 중입니다..."):
            try:
                # 1. 차트 계산 (tools.py 실행 및 결과 캡처)
                # print로 출력되는 내용을 변수로 가로채기 위한 트릭
                captured_output = io.StringIO()
                sys.stdout = captured_output
                
                calculate_chart_detailed(
                    birth_date.year, birth_date.month, birth_date.day,
                    birth_time.hour, birth_time.minute
                )
                
                sys.stdout = sys.__stdout__ # 원상복구
                chart_data = captured_output.getvalue()

                # 2. rules.txt 읽기
                try:
                    with open("rules.txt", "r", encoding="utf-8") as f:
                        rules_data = f.read()
                except:
                    rules_data = "기본 고전 점성학 규칙 적용."

                # 3. AI(LLM)에게 해석 요청
                client = OpenAI(api_key=api_key)
                
                system_prompt = f"""
                당신은 17세기 윌리엄 릴리 전통을 따르는 엄격한 고전 점성가입니다.
                다음의 [차트 데이터]와 [해석 규칙]을 바탕으로 사용자의 질문에 답하십시오.
                
                [안전 수칙]
                - 죽음, 수명, 심각한 질병(암 등)은 절대 언급 금지. "건강의 흐름"으로만 표현.
                - 단정적 예언을 하되, 끝에는 "결정은 당신의 몫"임을 명시.
                - 말투: 권위있고 냉철하게 (팩폭). 위로하지 마십시오.

                [해석 규칙]
                {rules_data}
                """

                user_prompt = f"""
                [차트 데이터]
                {chart_data}

                [사용자 질문]
                {user_question}
                """

                response = client.chat.completions.create(
                    model="gpt-4o", # 또는 gpt-3.5-turbo
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ]
                )

                answer = response.choices[0].message.content

                # --- [5] 결과 보여주기 ---
                st.success("분석이 완료되었습니다.")
                
                st.markdown("#### 📜 당신의 천궁도 분석")
                with st.expander("상세 차트 데이터 보기 (전문가용)"):
                    st.code(chart_data)
                
                st.markdown("#### 🔮 점성가의 답변")
                st.write(answer)
                
                st.markdown("---")
                st.markdown("<div class='disclaimer'>본 결과는 시뮬레이션이며, 실제 삶의 결정에 대한 책임은 본인에게 있습니다.</div>", unsafe_allow_html=True)

            except Exception as e:
                st.error(f"오류가 발생했습니다: {e}")