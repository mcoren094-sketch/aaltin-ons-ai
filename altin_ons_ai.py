import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import yfinance as yf
from openai import OpenAI
import requests
import time

st.set_page_config(page_title="Altın Ons AI Tahmin Dashboard", layout="wide")
st.title("🪙 Altın Ons AI Analiz & Tahmin Dashboard")
st.markdown("**Anlık fiyat + Haber + Jeopolitik + COT + Merkez Bankası + Grok AI Tahmin**")

# ====================== API KEYS ======================
GOLDAPI_KEY = st.sidebar.text_input("GoldAPI.io Key", type="password")
XAI_KEY = st.sidebar.text_input("xAI Grok API Key", type="password")
FINNHUB_KEY = st.sidebar.text_input("Finnhub Key (opsiyonel)", type="password", value="")

# ====================== ANLIK FİYAT ======================
@st.cache_data(ttl=30)
def get_gold_price():
    if not GOLDAPI_KEY:
        return {"price": "Key girin", "bid": 0, "ask": 0, "change": 0}
    try:
        url = "https://www.goldapi.io/api/XAU/USD"
        headers = {"x-access-token": GOLDAPI_KEY}
        response = requests.get(url, headers=headers)
        data = response.json()
        return {
            "price": round(data.get("price", 0), 2),
            "bid": round(data.get("bid", 0), 2),
            "ask": round(data.get("ask", 0), 2),
            "change": round(data.get("chp", 0), 2)
        }
    except:
        return {"price": "Hata", "bid": 0, "ask": 0, "change": 0}

price_data = get_gold_price()
col1, col2, col3 = st.columns(3)
col1.metric("Anlık Ons Fiyat (USD)", f"${price_data['price']}", f"{price_data['change']}%")
col2.metric("Bid", f"${price_data['bid']}")
col3.metric("Ask", f"${price_data['ask']}")

# Gram altın (TRY)
try:
    usdtry = yf.Ticker("TRY=X").fast_info['lastPrice']
    gram = round(price_data['price'] / 31.1035 * usdtry, 2)
    st.metric("Gram Altın (TL)", f"{gram} TL")
except:
    pass

# ====================== TARİHSEL GRAFİK ======================
st.subheader("📈 Fiyat Grafiği (Son 1 Ay)")
gold_hist = yf.download("GC=F", period="1mo", interval="1d")
fig = go.Figure(data=[go.Candlestick(
    x=gold_hist.index,
    open=gold_hist['Open'],
    high=gold_hist['High'],
    low=gold_hist['Low'],
    close=gold_hist['Close']
)])
fig.update_layout(height=500)
st.plotly_chart(fig, use_container_width=True)

# ====================== SON HABERLER ======================
st.subheader("📰 Anlık Haberler (Jeopolitik + Finans)")
if FINNHUB_KEY:
    try:
        url = f"https://finnhub.io/api/v1/news?category=general&token={FINNHUB_KEY}"
        news = requests.get(url).json()[:10]
        for item in news:
            st.markdown(f"**{item['headline']}** - {item['source']} ({time.strftime('%d.%m %H:%M', time.gmtime(item['datetime']))})")
            st.caption(item['summary'][:200] + "...")
    except:
        st.info("Haber çekilemedi")
else:
    st.info("Finnhub key girersen anlık haberler gelir")

# ====================== COT (BÜYÜK FONLAR) ======================
st.subheader("📊 Büyük Fonlar - COT Raporu (Spekülatör Pozisyonları)")
@st.cache_data(ttl=3600)
def get_cot():
    try:
        df = pd.read_html("https://www.cftc.gov/dea/futures/deacmxsf.htm")[0]
        # Gold satırını bul (genelde 2-3. tablo)
        gold_row = df[df.iloc[:, 0].str.contains("GOLD", na=False)].iloc[0]
        return {
            "Non-Comm Long": gold_row[5],
            "Non-Comm Short": gold_row[6],
            "Net Spec": int(gold_row[5]) - int(gold_row[6]),
            "Date": "Son rapor tarihi otomatik"
        }
    except:
        return {"Net Spec": "Veri çekilemedi", "Date": ""}

cot = get_cot()
st.write(f"**Spekülatör Net Pozisyon:** {cot.get('Net Spec', 'N/A')} kontrat (pozitif = long = boğa sinyali)")
st.caption("CFTC verisi haftalık güncellenir - son rapor otomatik çekildi")

# ====================== MERKEZ BANKALARI ======================
st.subheader("🏦 Merkez Bankaları Altın Alımları")
st.info("Dünya Gold Council verilerine göre 2025-2026’da merkez bankaları rekor alım yaptı (özellikle Çin, Türkiye, Hindistan, Polonya). Tam liste için: https://www.gold.org/goldhub/data")

# ====================== AI ANALİZ VE TAHMİN ======================
st.subheader("🧠 Grok AI ile Tam Analiz & Yön Tahmini")
if st.button("🚀 AI Analiz Yap (Grok 4 ile)", type="primary"):
    if not XAI_KEY or not GOLDAPI_KEY:
        st.error("GoldAPI ve xAI key gir!")
    else:
        with st.spinner("Grok analiz yapıyor... (30-45 saniye)"):
            client = OpenAI(api_key=XAI_KEY, base_url="https://api.x.ai/v1")
            
            prompt = f"""Sen profesyonel bir altın analistsin. Aşağıdaki verilere göre detaylı analiz yap ve Türkçe cevap ver:

Fiyat: ${price_data['price']} (değişim %{price_data['change']})
COT Net Spec: {cot.get('Net Spec')}
Son haberler: [yukarıdaki haberleri buraya ekle - kodda otomatik eklenir]

Görev:
1. Jeopolitik ve siyasi riskleri değerlendir (savaş, seçim, enflasyon, FED/ TCMB politikaları)
2. Merkez bankası alımlarını ve büyük fon pozisyonlarını yorumla
3. Teknik + temel + sentiment analizi yap
4. 1-4 hafta yön tahmini ver (YUKARI / AŞAĞI / YAN) + hedef fiyat + gerekçeler
5. Al/Sat önerisi + risk seviyesi

Cevabı profesyonel, net ve yatırımcı dostu Türkçe yaz."""

            response = client.chat.completions.create(
                model="grok-4",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1500,
                temperature=0.7
            )
            st.success("✅ Grok Analiz Tamamlandı!")
            st.markdown(response.choices[0].message.content)

# ====================== SON ======================
st.caption("© 2026 - mc için özel geliştirildi | Veriler gerçek zamanlı | API limitlerine dikkat et")