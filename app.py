"""
Wikipedia Page Views - aplikacja Streamlit
-------------------------------------------
Pozwala wpisać tytuł strony Wikipedii i zakres dat,
a następnie pobiera dane o odsłonach z Wikimedia REST API
i rysuje wykres.
"""

import streamlit as st
import requests
import pandas as pd
from datetime import date, timedelta


st.set_page_config(page_title="Wikipedia Page Views", page_icon="📈", layout="wide")

st.title("📈 Wikipedia Page Views")
st.markdown(
    "Wpisz tytuł strony Wikipedii (tak jak w adresie URL, "
    "np. `Apple_Inc.`, `Tesla,_Inc.`, `Bitcoin`) oraz zakres dat."
)


def fetch_pageviews(article: str, start: str, end: str, lang: str = "en") -> pd.DataFrame:
    url = (
        f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"{lang}.wikipedia/all-access/all-agents/{article}/daily/{start}/{end}"
    )
    headers = {"User-Agent": "wiki-pageviews-streamlit/1.0 (kontakt@example.com)"}
    resp = requests.get(url, headers=headers, timeout=30)

    if resp.status_code == 404:
        raise ValueError(
            f"Nie znaleziono danych dla strony '{article}' (lang={lang}). "
            f"Sprawdź dokładną nazwę strony - musi być identyczna jak w URL Wikipedii."
        )
    resp.raise_for_status()

    data = resp.json()
    items = data.get("items", [])
    if not items:
        raise ValueError("API zwróciło pustą listę danych - sprawdź zakres dat i nazwę strony.")

    df = pd.DataFrame(items)
    df["date"] = pd.to_datetime(df["timestamp"].str[:8], format="%Y%m%d")
    df = df[["date", "views"]].sort_values("date").reset_index(drop=True)
    return df


# --- Formularz wejściowy ---
col1, col2, col3, col4 = st.columns([2, 1, 1, 1])

with col1:
    article = st.text_input("Tytuł strony Wikipedii", value="Apple_Inc.")

with col2:
    lang = st.text_input("Język (kod)", value="en", max_chars=5)

with col3:
    start_date = st.date_input(
        "Data początkowa",
        value=date.today() - timedelta(days=365),
    )

with col4:
    end_date = st.date_input("Data końcowa", value=date.today())

run = st.button("Pobierz dane i pokaż wykres", type="primary")

if run:
    if start_date > end_date:
        st.error("Data początkowa musi być wcześniejsza niż data końcowa.")
    elif not article.strip():
        st.error("Podaj tytuł strony Wikipedii.")
    else:
        start_str = start_date.strftime("%Y%m%d")
        end_str = end_date.strftime("%Y%m%d")

        with st.spinner("Pobieram dane z Wikimedia API..."):
            try:
                df = fetch_pageviews(article.strip(), start_str, end_str, lang.strip())
            except Exception as e:
                st.error(f"Błąd: {e}")
                df = None

        if df is not None and not df.empty:
            st.success(f"Pobrano {len(df)} dni danych dla '{article}'.")

            st.line_chart(df.set_index("date")["views"], color="#469e48")

            with st.expander("Pokaż surowe dane / pobierz CSV"):
                st.dataframe(df, use_container_width=True)
                csv = df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "Pobierz jako CSV",
                    data=csv,
                    file_name=f"{article}_pageviews.csv",
                    mime="text/csv",
                )

st.markdown("---")
st.caption(
    "Dane pochodzą z publicznego Wikimedia Pageviews API. "
    "Nazwę strony znajdziesz w adresie URL Wikipedii, np. "
    "dla https://en.wikipedia.org/wiki/Apple_Inc. wpisz `Apple_Inc.`"
)
