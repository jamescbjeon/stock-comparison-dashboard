import pandas as pd
import yfinance as yf
from datetime import date, timedelta
from dash import Dash, dcc, html, Input, Output
import plotly.graph_objs as go

# === 1. CSV 파일 로드 ===
tickers_df = pd.read_csv("tickers.csv")
# tickers_df['ticker'] = tickers_df['ticker'].astype(str).str.zfill(6)

# === 2. 기본 설정 ===
today = date.today()
yesterday = today - timedelta(days=1)

# 기본 종목 (야후파이낸스 코드 + 이름)
default_tickers = {
    '^GSPC': 'S&P 500',
    '^NDX': 'NASDAQ 100',
    '^KS11': 'KOSPI'
}

# === 3. Dash 앱 초기화 ===
app = Dash(__name__)
app.title = "Stock Comparison Dashboard"

# === 4. 레이아웃 구성 ===
app.layout = html.Div([
    html.H2("📈 Stock Comparison Dashboard", style={'textAlign': 'center'}),

    # 날짜 및 기간 선택
    html.Div([
        html.Label("시작일자"),
        dcc.DatePickerSingle(
            id='start-date',
            min_date_allowed=date(2000, 1, 1),
            max_date_allowed=today,
            initial_visible_month=date(2025, 1, 1),
            date=date(2025, 1, 1)
        ),

        html.Label("종료일자", style={'marginLeft': '30px'}),
        dcc.DatePickerSingle(
            id='end-date',
            min_date_allowed=date(2000, 1, 1),
            max_date_allowed=today,
            initial_visible_month=today,
            date=yesterday
        ),

        html.Label("기간 선택", style={'marginLeft': '30px'}),
        dcc.Dropdown(
            id='period-select',
            options=[
                {'label': '1개월', 'value': '1M'},
                {'label': '3개월', 'value': '3M'},
                {'label': '6개월', 'value': '6M'},
                {'label': '1년', 'value': '1Y'},
                {'label': '2년', 'value': '2Y'},
                {'label': '3년', 'value': '3Y'},
                {'label': '5년', 'value': '5Y'},
            ],
            placeholder="기간 선택",
            style={'width': '150px'}
        ),
    ], style={'marginBottom': '20px', 'display': 'flex', 'alignItems': 'center', 'gap': '10px'}),

    # 종목 선택
    html.Div([
        html.Label("드롭다운 1"),
        dcc.Dropdown(
            id='dropdown1',
            options=[{'label': row['name'], 'value': row['ticker']} for _, row in tickers_df.iterrows()],
            value=None,
            style={'width': '30%'}
        ),
        html.Label("드롭다운 2", style={'marginLeft': '30px'}),
        dcc.Dropdown(
            id='dropdown2',
            options=[{'label': row['name'], 'value': row['ticker']} for _, row in tickers_df.iterrows()],
            value=None,
            style={'width': '30%'}
        ),
        html.Label("드롭다운 3", style={'marginLeft': '30px'}),
        dcc.Dropdown(
            id='dropdown3',
            options=[{'label': row['name'], 'value': row['ticker']} for _, row in tickers_df.iterrows()],
            value=None,
            style={'width': '30%'}
        ),
    ], style={'display': 'flex', 'alignItems': 'center', 'gap': '10px'}),

    html.Br(),

    # 그래프 출력
    html.Div([
        dcc.Graph(id='price-chart')
    ])
])

# === 5. 기간 드롭다운 선택 시 시작일 자동 조정 ===
@app.callback(
    Output('start-date', 'date'),
    Input('period-select', 'value'),
    Input('end-date', 'date')
)
def update_start_date(period, end_date):
    if not period or not end_date:
        return date(2025, 1, 1)

    end_date = pd.to_datetime(end_date).date()
    if period.endswith('M'):
        months = int(period[:-1])
        start_date = end_date - pd.DateOffset(months=months)
    elif period.endswith('Y'):
        years = int(period[:-1])
        start_date = end_date - pd.DateOffset(years=years)
    else:
        start_date = end_date

    return start_date.date()


# === 6. 그래프 업데이트 ===
@app.callback(
    Output('price-chart', 'figure'),
    Input('start-date', 'date'),
    Input('end-date', 'date'),
    Input('dropdown1', 'value'),
    Input('dropdown2', 'value'),
    Input('dropdown3', 'value')
)
def update_chart(start_date, end_date, t1, t2, t3):
    tickers = [t for t in [t1, t2, t3] if t]

    # 아무것도 선택 안 했을 경우 기본 종목 사용
    if not any([t1, t2, t3]):
        tickers = list(default_tickers.keys())
    else:
        # 개별 기본값 보완
        if not t1: tickers.insert(0, '^GSPC')
        if not t2: tickers.insert(1, '^NDX')
        if not t3: tickers.append('^KS11')

    fig = go.Figure()

    for t in tickers:
        # 종목명 매칭
        if t in default_tickers:
            name = default_tickers[t]
        else:
            match = tickers_df[tickers_df['ticker'] == str(t).replace('.KS', '')]
            name = match['name'].values[0] if not match.empty else t

        # yfinance용 티커 수정 (.KS 추가)
        yf_ticker = t if not t.isdigit() else t + ".KS"

        try:
            data = yf.download(yf_ticker, start=start_date, end=end_date, auto_adjust=False)
            if data.empty:
                continue
            data['Normalized'] = data['Close'] / data['Close'].iloc[0] * 100
            fig.add_trace(go.Scatter(x=data.index, y=data['Normalized'], mode='lines', name=name))
        except Exception as e:
            print(f"❌ {t} 다운로드 실패:", e)

    if not fig.data:
        fig.add_annotation(text="데이터를 불러올 수 없습니다.", showarrow=False, font=dict(size=16))

    fig.update_layout(
        title=f"Stock Comparison ({start_date} ~ {end_date})",
        xaxis_title="Date",
        yaxis_title="Normalized Price (Start=100)",
        template="plotly_white",
        legend=dict(x=0, y=1)
    )
    return fig


# === 7. 앱 실행 ===
if __name__ == '__main__':
    app.run()
