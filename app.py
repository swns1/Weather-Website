import os
import requests
from flask import Flask, request, render_template_string
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("WEATHER_API_KEY")
ENDPOINT = "https://api.openweathermap.org/data/2.5/forecast"

app = Flask(__name__)

# Wallpaper map (dynamic backgrounds based on description keywords)
WALLPAPER_MAP = {
    "clear": "https://images.unsplash.com/photo-1501973801540-537f08ccae7b?auto=format&fit=crop&w=1470&q=80",
    "cloud": "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=1470&q=80",
    "rain": "https://images.unsplash.com/photo-1527766833261-b09c3163a791?auto=format&fit=crop&w=1470&q=80",
    "storm": "https://images.unsplash.com/photo-1501594907352-04cda38ebc29?auto=format&fit=crop&w=1470&q=80",
    "snow": "https://images.unsplash.com/photo-1600359754812-1d4e37f9d7c7?auto=format&fit=crop&w=1470&q=80",
    "fog": "https://images.unsplash.com/photo-1506748686214-e9df14d4d9d0?auto=format&fit=crop&w=1470&q=80",
}

# Inline HTML template
TEMPLATE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Weather Forecast (12h)</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<style>
    body {
        background: url('{{ bg_image }}') no-repeat center center fixed;
        background-size: cover;
        color: #fff;
    }
    .overlay {
        background: rgba(0, 0, 0, 0.55);
        min-height: 100vh;
        padding: 40px 0;
    }
    .card {
        background: rgba(255, 255, 255, 0.9);
        color: #333;
        border-radius: 1rem;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
    }
    h1, h2 {
        text-shadow: 2px 2px 6px rgba(0, 0, 0, 0.5);
    }
    .badge-soft {
        background: rgba(255, 255, 255, 0.3);
        color: #fff;
    }
</style>
</head>
<body>
<div class="overlay">
<div class="container py-5">
  <h1 class="text-center mb-4">Weather Forecast (Next 12 Hours)</h1>

  <!-- Form -->
  <form method="POST" class="card p-4 mb-4">
    <div class="row g-3 align-items-center">
      <div class="col-md-6">
        <div class="input-group">
          <span class="input-group-text">Latitude</span>
          <input type="number" step="any" class="form-control" name="latitude" placeholder="e.g. 13.7504" value="{{ lat or '' }}" required>
        </div>
      </div>
      <div class="col-md-6">
        <div class="input-group">
          <span class="input-group-text">Longitude</span>
          <input type="number" step="any" class="form-control" name="longitude" placeholder="e.g. 121.3770" value="{{ lon or '' }}" required>
        </div>
      </div>
    </div>
    <button type="submit" class="btn btn-primary mt-3 w-100">Get Weather</button>

    {% if error %}
      <div class="alert alert-danger mt-3 mb-0">{{ error }}</div>
    {% endif %}
  </form>

  {% if city %}
    <div class="text-center mb-4">
      <h2 class="mb-1">{{ city.name }}, {{ city.country }}</h2>
      <span class="badge badge-soft rounded-pill px-3">Timezone: {{ city.timezone }} sec</span>
    </div>
  {% endif %}

  {% if weather %}
    <div class="row g-3">
      {% for item in weather %}
        <div class="col-12 col-md-6 col-lg-3">
          <div class="card p-3 text-center h-100">
            <div class="small text-muted">{{ item.dt_txt }}</div>
            <img src="{{ item.icon }}" alt="icon" width="80" height="80" class="mx-auto my-2">
            <h5 class="mb-1">{{ item.descrip }}</h5>
            <div class="mb-2">
              <strong>{{ item.temp }}°C</strong>
              <div class="small text-muted">Feels like {{ item.feels_like }}°C</div>
            </div>
            <div class="small">
              <div><strong>Wind:</strong> {{ item.speed }} km/h{% if item.gust is not none %} (gust {{ item.gust }} km/h){% endif %}</div>
              <div><strong>Humidity:</strong> {{ item.humidity }}%</div>
            </div>
          </div>
        </div>
      {% endfor %}
    </div>
  {% endif %}
</div>
</div>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""

class Data:
    def __init__(self, lat, lon):
        if not API_KEY:
            raise RuntimeError("Missing WEATHER_API_KEY in your environment or .env file.")
        params = {
            "lat": lat,
            "lon": lon,
            "appid": API_KEY,
            "cnt": 4,  # 4 x 3h = 12 hours
        }
        r = requests.get(ENDPOINT, params=params, timeout=15)
        r.raise_for_status()
        self.data = r.json()
        self.city = self.data.get("city", {})
        self.weather = []
        self._list_weather()

    def _list_weather(self):
        items = self.data.get("list", [])[:4]
        for d in items:
            icon_code = d["weather"][0]["icon"]
            gust = d.get("wind", {}).get("gust")
            self.weather.append({
                "dt_txt": d.get("dt_txt"),
                "temp": round(d["main"]["temp"] - 273.15, 2),
                "feels_like": round(d["main"]["feels_like"] - 273.15, 2),
                "speed": round(d["wind"]["speed"] * 3.6, 2),
                "gust": round(gust * 3.6, 2) if gust is not None else None,
                "descrip": d["weather"][0]["description"].capitalize(),
                "icon": f"https://openweathermap.org/img/wn/{icon_code}@2x.png",
                "humidity": d["main"]["humidity"],
            })

@app.route("/", methods=["GET", "POST"])
def index():
    lat = request.form.get("latitude")
    lon = request.form.get("longitude")
    weather = None
    city = None
    error = None
    bg_image = "https://images.unsplash.com/photo-1501630834273-4b5604d2ee31?auto=format&fit=crop&w=1470&q=80"  # Default background

    if request.method == "POST":
        try:
            if not lat or not lon:
                raise ValueError("Please provide both latitude and longitude.")
            float(lat); float(lon)

            data = Data(lat.strip(), lon.strip())
            weather = data.weather
            city = data.city

            # ✅ Determine background based on first forecast description
            if weather:
                desc = weather[0]["descrip"].lower()
                for key, img_url in WALLPAPER_MAP.items():
                    if key in desc:
                        bg_image = img_url
                        break
        except Exception as e:
            error = str(e)

    return render_template_string(TEMPLATE, weather=weather, city=city, lat=lat, lon=lon, error=error, bg_image=bg_image)

if __name__ == "__main__":
    app.run(debug=True)
