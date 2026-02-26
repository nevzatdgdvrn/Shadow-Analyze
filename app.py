from flask import Flask, render_template, request, session
from timezonefinder import TimezoneFinder
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from pvlib import solarposition
from datetime import datetime
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
app.config['STATIC_FOLDER'] = 'static'


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        session['coordinates'] = {
            'lat': request.form.get('lat'),
            'lng': request.form.get('lng')
        }
    return render_template("index.html")


@app.route("/map")
def map_view():
    return render_template("map.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    data = {
        'lat': float(request.form.get('lat')),
        'lng': float(request.form.get('lng')),
        'panel_hyp': float(request.form.get('panel_hyp')),
        'panel_slope': float(request.form.get('panel_slope')),
        'elevation_diff': float(request.form.get('elevation_diff')),
        'date': request.form.get('date')
    }
    print(data['date'])
    panel_height = data['panel_hyp'] * np.sin(np.radians(data['panel_slope'])) + data['elevation_diff']
    panel_insole_length = data['panel_hyp'] * np.cos(np.radians(data['panel_slope']))

    tz_finder = TimezoneFinder()
    time_zone = tz_finder.timezone_at(lat=data['lat'], lng=data['lng'])
    
    time_range = pd.date_range(
        start=f"{data['date']} 12:00", 
        end=f"{data['date']} 12:01", 
        freq="1min", 
        tz=time_zone
    )
    
    solar_pos = solarposition.get_solarposition(
        time_range, 
        data['lat'], 
        data['lng']
    )
    
    solar_elevation = solar_pos['apparent_elevation'].values[0]
    sol_angle_radian = np.radians(solar_elevation)
    shadow_length = panel_height / np.tan(sol_angle_radian)
    
    table_starting = 0
    table_2_starting = table_starting + shadow_length
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=[table_starting, table_starting + panel_insole_length],
        y=[0, panel_height - data['elevation_diff']],
        mode='lines',
        name='Panel 1',
        line=dict(color='blue', width=2)
    ))
    
    fig.add_trace(go.Scatter(
        x=[table_starting + panel_insole_length, table_starting + panel_insole_length + shadow_length],
        y=[panel_height - data['elevation_diff'], 0],
        mode='lines',
        name='Panel 1 Gölgesi',
        line=dict(color='gray', dash='dash')
    ))
    
    fig.add_trace(go.Scatter(
        x=[table_2_starting, table_2_starting + panel_insole_length],
        y=[0, panel_height],
        mode='lines',
        name='Panel 2',
        line=dict(color='blue', width=2)
    ))
    
    fig.add_shape(
        type='line',
        x0=table_2_starting, x1=table_2_starting,
        y0=0, y1=panel_height,
        line=dict(color='green', dash='dot'),
        name='Önerilen Sehpa Mesafesi'
    )
    
    fig.add_annotation(
        x=table_2_starting / 2,
        y=panel_height / 3,
        text=f"Gölge Mesafesi: {shadow_length:.2f} m",
        showarrow=False,
        font=dict(color='green', size=12),
        bgcolor='white',
        bordercolor='green'
    )
    
    fig.update_layout(
        title="Gölgeleme ve Sehpa Mesafesi (Kot Farkı Dahil)",
        xaxis_title="Mesafe (metre)",
        yaxis_title="Yükseklik (metre)",
        legend_title="Bileşenler",
        template="plotly_white"
    )
    
    plot_html = fig.to_html(full_html=False)
    
    return render_template( template_name_or_list="results.html", 
                            data=data,
                            plot_html=plot_html,
                            lat=data['lat'],
                            lng=data['lng'],
                            panel_hyp=data['panel_hyp'],
                            panel_height=panel_height,
                            panel_insole_length=panel_insole_length,
                            panel_slope=data['panel_slope'],
                            elevation_diff=data['elevation_diff'],
                            shadow_length=shadow_length,
                            date=datetime.strptime(data['date'], '%Y-%m-%d')
                        )



if __name__ == "__main__":
    app.run(debug=True)