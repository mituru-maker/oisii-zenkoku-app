import streamlit as st
import google.generativeai as genai
import re
from urllib.parse import quote

# APIキーの設定
def setup_api_key():
    api_key = None
    try:
        if "GOOGLE_API_KEY" in st.secrets:
            api_key = st.secrets["GOOGLE_API_KEY"]
    except Exception:
        pass
    
    if not api_key:
        api_key = st.sidebar.text_input("Google APIキーを入力してください", type="password")
        if not api_key:
            st.sidebar.warning("APIキーが必要です")
            return None
    
    genai.configure(api_key=api_key)
    return api_key

# 地域リスト
regions = {
    "北海道・東北": ["北海道", "青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県"],
    "関東": ["茨城県", "栃木県", "群馬県", "埼玉県", "千葉県", "東京都", "神奈川県"],
    "中部": ["新潟県", "富山県", "石川県", "福井県", "山梨県", "長野県", "岐阜県", "静岡県", "愛知県"],
    "関西": ["三重県", "滋賀県", "京都府", "大阪府", "兵庫県", "奈良県", "和歌山県"],
    "中国": ["鳥取県", "島根県", "岡山県", "広島県", "山口県"],
    "四国": ["徳島県", "香川県", "愛媛県", "高知県"],
    "九州・沖縄": ["福岡県", "佐賀県", "長崎県", "熊本県", "大分県", "宮崎県", "鹿児島県", "沖縄県"]
}

# AIに送信するプロンプト
def create_prompt(prefecture):
    prompt = f"""
あなたは日本全国の郷土料理とB級グルメに精通した「超一流のグルメガイド」です。

指定された都道府県の「これだけは食べてほしい」という逸品を1つ選んでください。

都道府県：{prefecture}

以下の形式で出力してください：

① 料理名（大きな見出し）

② その料理の魅力的な解説（300文字程度）

③ その料理に合う「おすすめの飲み物」や「最高のシチュエーション」

④ Google画像検索用のキーワード
"""
    return prompt

# AIからの回答を解析
def parse_ai_response(response):
    text = response.text
    
    # 料理名を抽出（①のマークから次のマークまで）
    dish_match = re.search(r'①\s*(.+?)(?=②|$)', text, re.DOTALL)
    dish_name = dish_match.group(1).strip() if dish_match else ""
    
    # 解説を抽出（②のマークから次のマークまで）
    description_match = re.search(r'②\s*(.+?)(?=③|$)', text, re.DOTALL)
    description = description_match.group(1).strip() if description_match else ""
    
    # おすすめを抽出（③のマークから次のマークまで）
    recommendation_match = re.search(r'③\s*(.+?)(?=④|$)', text, re.DOTALL)
    recommendation = recommendation_match.group(1).strip() if recommendation_match else ""
    
    # 検索キーワードを抽出（④のマークから最後まで）
    keyword_match = re.search(r'④\s*(.+?)$', text, re.DOTALL)
    search_keyword = keyword_match.group(1).strip() if keyword_match else ""
    
    return {
        "dish_name": dish_name,
        "description": description,
        "recommendation": recommendation,
        "search_keyword": search_keyword
    }

# メインアプリ
def main():
    st.set_page_config(
        page_title="全国おいしいもの探訪 AI",
        page_icon="🍽️",
        layout="wide"
    )
    
    st.title("🍽️ 全国おいしいもの探訪 AI")
    st.markdown("---")
    
    # APIキーの設定
    api_key = setup_api_key()
    if not api_key:
        st.stop()
    
    # サイドバーで入力
    st.sidebar.header("🗾 探索する地域")
    
    # 地域選択
    selected_region = st.sidebar.selectbox(
        "地域を選択してください",
        list(regions.keys())
    )
    
    # 都道府県選択（地域に基づいて自動更新）
    prefectures = regions[selected_region]
    selected_prefecture = st.sidebar.selectbox(
        "都道府県を選択してください",
        prefectures
    )
    
    # 探すボタン
    if st.sidebar.button("🔍 探す", type="primary"):
        with st.spinner(f"{selected_prefecture}の逸品を探しています..."):
            try:
                # モデルの初期化
                model = genai.GenerativeModel('gemini-3-flash-preview')
                
                # プロンプトの作成と実行
                prompt = create_prompt(selected_prefecture)
                response = model.generate_content(prompt)
                
                # 回答の解析
                result = parse_ai_response(response)
                
                # 結果の表示
                st.balloons()
                
                # 料理名
                st.markdown(f"## 🍴 {result['dish_name']}")
                
                # 解説
                st.info(f"📝 {result['description']}")
                
                # おすすめ
                st.success(f"🥂 {result['recommendation']}")
                
                # リンクボタン
                col1, col2 = st.columns(2)
                
                with col1:
                    google_search_url = f"https://www.google.com/search?q={quote(result['dish_name'] + ' ' + selected_prefecture + ' 画像')}&tbm=isch"
                    st.markdown(f"""
                    <a href="{google_search_url}" target="_blank">
                        <button style="width: 100%; padding: 12px; font-size: 16px; background-color: #4285f4; color: white; border: none; border-radius: 8px; cursor: pointer;">
                            🖼️ Googleで実際の画像を見る
                        </button>
                    </a>
                    """, unsafe_allow_html=True)
                
                with col2:
                    tabelog_search_url = f"https://tabelog.com/keywords/{quote(result['dish_name'])}/japan/{quote(selected_prefecture)}/"
                    st.markdown(f"""
                    <a href="{tabelog_search_url}" target="_blank">
                        <button style="width: 100%; padding: 12px; font-size: 16px; background-color: #ff6b35; color: white; border: none; border-radius: 8px; cursor: pointer;">
                            🔍 食べログで周辺のお店を探す
                        </button>
                    </a>
                    """, unsafe_allow_html=True)
                
                # 検索キーワード（参考情報）
                with st.expander("🔍 検索キーワード（参考）"):
                    st.code(result['search_keyword'])
                
            except Exception as e:
                st.error(f"エラーが発生しました: {str(e)}")
                st.info("APIキーが正しいか確認してください。")
    
    # 使い方
    with st.expander("📖 使い方"):
        st.markdown("""
        1. サイドバーから探索したい地域を選択します
        2. 都道府県を選択します
        3. 「探す」ボタンをクリックします
        4. AIがおすすめの郷土料理・B級グルメを紹介します
        5. 画像検索やお店探索のリンクから詳細情報を確認できます
        """)
    
    # フッター
    st.markdown("---")
    st.markdown("💡 ** powered by Google Gemini AI **")

if __name__ == "__main__":
    main()
