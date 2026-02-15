# tools.py (설정: Tropical Zodiac + Regiomontanus System)
import sys
import math
from skyfield.api import load, Topos

# --- [설정] ---
ZODIAC = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 
          'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces']

def normalize(deg): return deg % 360

def get_sign_info(lon):
    """360도 경도를 별자리와 도수로 변환"""
    lon = normalize(lon)
    idx = int(lon / 30)
    sign = ZODIAC[idx % 12]
    deg = lon % 30
    return sign, deg, lon

# --- [핵심] 레기오몬타누스 하우스 계산 (Trigonometry) ---
def calculate_regiomontanus_cusps(ramc_rad, eps_rad, lat_rad):
    """
    RAMC(적경), Epsilon(황도경사각), Latitude(위도)를 이용해
    레기오몬타누스 하우스 커스프(1~12)를 계산
    """
    cusps = {}
    
    # 10하우스 (MC) & 4하우스 (IC)
    mc_rad = math.atan2(math.tan(ramc_rad), math.cos(eps_rad))
    # 사분면 보정
    if math.cos(ramc_rad) < 0: mc_rad += math.pi
    elif math.sin(ramc_rad) < 0: mc_rad += 2*math.pi
    
    cusps[10] = normalize(math.degrees(mc_rad))
    cusps[4] = normalize(cusps[10] + 180)

    # 나머지 하우스 (11, 12, 1, 2, 3) -> 대칭으로 5, 6, 7, 8, 9 구함
    # Regiomontanus는 적도를 30도씩 분할하여 지평선에 투영
    # H: 하우스 오프셋 (30, 60, 90...)
    
    # 하우스별 극(Pole)의 높이 계산이 핵심
    # tan(Pole) = tan(Lat) * sin(Offset)
    
    offsets = {
        11: 30, 12: 60, 
        1: 90, # ASC
        2: 120, 3: 150
    }
    
    for h, offset_deg in offsets.items():
        offset_rad = math.radians(offset_deg)
        
        # 1. 적도 상의 위치 (R)
        r = ramc_rad + offset_rad
        
        # 2. 하우스의 극(Pole) 계산
        # ASC(1하우스)는 위도 그대로 사용, 나머지는 비례 배분
        if h == 1:
            pole = lat_rad
        else:
            # 공식: tan(Pole) = tan(Lat) * sin(HousePosition)
            # HousePosition: 11H=30, 12H=60 ...
            # 주의: 위 공식은 Prime Vertical 기준.
            # Regio 표준 공식:
            # pole = atan( tan(Lat) * sin(offset from MC) )
            # 11H(30 from MC), 12H(60 from MC), 1H(90 from MC = Lat)
            dist_from_mc = offset_deg if h in [11, 12] else (180 - offset_deg) # 2H(60), 3H(30)
            if h == 1: dist_from_mc = 90
            
            pole = math.atan(math.tan(lat_rad) * math.sin(math.radians(dist_from_mc)))

        # 3. 커스프 계산 (Oblique Ascension)
        # tan(Cusp) = (sin(R) * cos(Eps) + tan(Pole) * sin(Eps)) / cos(R)
        top = math.sin(r) * math.cos(eps_rad) + math.tan(pole) * math.sin(eps_rad)
        bottom = math.cos(r)
        
        cusp_rad = math.atan2(top, bottom)
        cusp_deg = normalize(math.degrees(cusp_rad))
        
        cusps[h] = cusp_deg
        cusps[h+6 if h < 7 else h-6] = normalize(cusp_deg + 180) # 대칭 하우스

    return cusps

def get_house_number(planet_lon, cusps):
    """행성이 몇 하우스에 있는지 판별 (5도 규칙 적용 전)"""
    for i in range(1, 13):
        start = cusps[i]
        end = cusps[i+1] if i < 12 else cusps[1]
        
        p = normalize(planet_lon)
        s = normalize(start)
        e = normalize(end)
        
        if s < e:
            if s <= p < e: return i
        else: # 0도를 끼고 있는 경우 (예: 350도 ~ 10도)
            if s <= p or p < e: return i
    return 0

def calculate_chart_detailed(year, month, day, hour, minute, lat=37.56, lon=126.97):
    # 1. Skyfield 로드 (Tropical Zodiac 기본값)
    ts = load.timescale()
    t = ts.utc(int(year), int(month), int(day), int(hour) - 9, int(minute))
    eph = load('de421.bsp')
    earth = eph['earth']
    
    # 2. 천문 데이터 계산
    gast = t.gast
    lst = (gast + float(lon)/15.0) % 24
    ramc_rad = math.radians(lst * 15.0)
    eps_rad = math.radians(23.44) # 평균 황도경사각
    lat_rad = math.radians(float(lat))

    # 3. 레기오몬타누스 하우스 커스프 계산
    cusps = calculate_regiomontanus_cusps(ramc_rad, eps_rad, lat_rad)

    # 출력
    print(f"\n==== [ CHART: Tropical / Regiomontanus ] ====")
    print(f"Time: {year}-{month}-{day} {hour}:{minute} (KST)")
    
    print("\n[ House Cusps ]")
    for i in range(1, 13):
        sign, deg, _ = get_sign_info(cusps[i])
        print(f"House {i:2d}: {sign.ljust(11)} {deg:05.2f}°")
    print("-" * 40)

    # 4. 행성 위치 및 하우스 배치
    planets = {
        'Sun': eph['sun'], 'Moon': eph['moon'], 'Mercury': eph['mercury'],
        'Venus': eph['venus'], 'Mars': eph['mars'], 'Jupiter': eph['jupiter_barycenter'], 
        'Saturn': eph['saturn_barycenter']
    }
    
    p_data = {}
    for name, body in planets.items():
        astrometric = earth.at(t).observe(body)
        _, lon, _ = astrometric.apparent().ecliptic_latlon() # Apparent = Tropical
        p_deg = lon.degrees
        
        sign, deg, _ = get_sign_info(p_deg)
        house = get_house_number(p_deg, cusps)
        
        # 5도 규칙 (5-degree rule) 체크: 다음 하우스 커스프 5도 이내면 다음 하우스로 간주
        next_h = house + 1 if house < 12 else 1
        next_cusp = cusps[next_h]
        # 거리 계산 (단순화)
        dist = (next_cusp - p_deg) % 360
        if dist > 355: # 0도 넘어가는 경우 보정
            dist = (next_cusp - p_deg + 360) % 360
            
        note = ""
        # 5도 이내면 하우스 변경 (Regiomontanus 필수 규칙)
        # 정확한 거리 계산 필요하지만 여기선 약식으로 처리
        diff = (next_cusp - p_deg + 360) % 360
        if diff <= 5:
            house = next_h
            note = " (5° Rule Applied)"

        print(f"{name.ljust(8)}: {sign.ljust(11)} {deg:05.2f}° | {house} House{note}")
        p_data[name] = p_deg

    # 5. 포르투나 (Regiomontanus는 낮/밤 구분이 중요)
    # 태양이 지평선 위(7~12)인지 아래(1~6)인지로 낮밤 구분
    sun_h_raw = get_house_number(p_data['Sun'], cusps)
    is_day = sun_h_raw in [7, 8, 9, 10, 11, 12]
    
    asc = cusps[1]
    moon = p_data['Moon']
    sun = p_data['Sun']
    
    if is_day:
        pof = (asc + moon - sun) % 360
        f_type = "Day (ASC+Moon-Sun)"
    else:
        pof = (asc + sun - moon) % 360
        f_type = "Night (ASC+Sun-Moon)"
        
    p_sign, p_deg, _ = get_sign_info(pof)
    p_house = get_house_number(pof, cusps)
    
    print("-" * 40)
    print(f"💰 Fortuna : {p_sign} {p_deg:.2f}° | {p_house} House")
    print(f"   Type: {f_type}")
    print("=============================================")

if __name__ == "__main__":
    # 테스트용
    try:
        calculate_chart_detailed(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
    except:
        calculate_chart_detailed(2026, 2, 16, 12, 0)

        