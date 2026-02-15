# tools.py (하우스 & 포르투나 & 섹트 구분 기능 추가)
import sys
import math
from skyfield.api import load, Topos
from skyfield.data import hipparcos

# --- [설정] ---
ZODIAC = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 
          'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces']

# --- [핵심 함수] ---

def get_sign_info(lon_degrees):
    """0~360도 값을 별자리 이름, 인덱스(0~11), 도수로 변환"""
    lon_degrees = lon_degrees % 360
    idx = int(lon_degrees / 30)
    sign = ZODIAC[idx % 12]
    deg = lon_degrees % 30
    return sign, idx, deg

def get_whole_sign_house(asc_idx, planet_idx):
    """홀사인 하우스 계산 (ASC 별자리가 1하우스)"""
    # (행성 별자리 - ASC 별자리 + 12) % 12 + 1
    house_num = (planet_idx - asc_idx + 12) % 12 + 1
    return house_num

def calculate_ascendant(t, lat, lon):
    """ASC(상승점) 계산"""
    lst = t.gmst + lon / 15.0
    ramc = math.radians(lst * 15.0)
    epsilon = math.radians(23.44)
    latitude = math.radians(lat)

    top = -math.cos(ramc)
    bottom = (math.sin(ramc) * math.cos(epsilon)) + (math.tan(latitude) * math.sin(epsilon))
    
    asc_rad = math.atan2(top, bottom)
    return math.degrees(asc_rad) % 360

def calculate_chart_detailed(year, month, day, hour, minute, lat=37.56, lon=126.97):
    # NASA 데이터 로드
    ts = load.timescale()
    t = ts.utc(int(year), int(month), int(day), int(hour) - 9, int(minute))
    eph = load('de421.bsp')
    earth = eph['earth']
    location = earth + Topos(latitude_degrees=float(lat), longitude_degrees=float(lon))

    print(f"\n======== [ CLASSICAL CHART ] ========")
    print(f"Date: {year}-{month}-{day} {hour}:{minute} (KST)")
    
    # 1. 태양의 위치로 낮/밤(Sect) 구분
    sun_obs = location.at(t).observe(eph['sun'])
    alt, az, dist = sun_obs.apparent().altaz()
    is_day_chart = alt.degrees > 0
    sect_str = "Day Chart (Diurnal)" if is_day_chart else "Night Chart (Nocturnal)"
    print(f"Sect: {sect_str} (Sun Alt: {alt.degrees:.2f}°)")

    # 2. ASC 계산
    asc_val = calculate_ascendant(t, float(lat), float(lon))
    asc_sign, asc_idx, asc_deg = get_sign_info(asc_val)
    print(f"🏹 ASC (1st House) : {asc_sign} {asc_deg:.2f}°")
    print("-------------------------------------")

    # 3. 행성 좌표 계산 및 저장
    planets_map = {
        'Sun': eph['sun'], 'Moon': eph['moon'], 'Mercury': eph['mercury'],
        'Venus': eph['venus'], 'Mars': eph['mars'], 'Jupiter': eph['jupiter_barycenter'], 
        'Saturn': eph['saturn_barycenter']
    }
    
    p_positions = {} # 포르투나 계산용

    # 행성 출력 루프
    for name, body in planets_map.items():
        astrometric = earth.at(t).observe(body)
        _, lon_ecl, _ = astrometric.ecliptic_latlon()
        p_val = lon_ecl.degrees
        p_positions[name] = p_val
        
        sign, idx, deg = get_sign_info(p_val)
        house = get_whole_sign_house(asc_idx, idx)
        
        # 강조 표시
        note = ""
        if name == 'Sun': note = " [생명력]"
        if name == 'Moon': note = " [육체/감정]"
        
        print(f"{name.ljust(8)}: {sign.ljust(11)} {deg:.2f}° | {str(house).rjust(2)} House{note}")

    print("-------------------------------------")

    # 4. 포르투나(Part of Fortune) 계산
    # 공식: 낮 = ASC + Moon - Sun / 밤 = ASC + Sun - Moon
    asc_lon = asc_val
    moon_lon = p_positions['Moon']
    sun_lon = p_positions['Sun']

    if is_day_chart:
        pof_lon = asc_lon + moon_lon - sun_lon
        formula = "(Day: ASC + Moon - Sun)"
    else:
        pof_lon = asc_lon + sun_lon - moon_lon
        formula = "(Night: ASC + Sun - Moon)"
    
    pof_lon = pof_lon % 360
    pof_sign, pof_idx, pof_deg = get_sign_info(pof_lon)
    pof_house = get_whole_sign_house(asc_idx, pof_idx)

    print(f"💰 Fortuna : {pof_sign} {pof_deg:.2f}° | {pof_house} House")
    print(f"   {formula}")
    print("=====================================")

if __name__ == "__main__":
    try:
        y, m, d, h, mn = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
        # 위도 경도 옵션 (없으면 서울)
        lat = sys.argv[6] if len(sys.argv) > 6 else 37.56
        lon = sys.argv[7] if len(sys.argv) > 7 else 126.97
        
        calculate_chart_detailed(y, m, d, h, mn, lat, lon)
    except Exception as e:
        print("Usage: python tools.py Y M D H M [Lat] [Lon]")
        # 테스트 (오늘 날짜)
        # calculate_chart_detailed(2026, 2, 15, 12, 0)

        