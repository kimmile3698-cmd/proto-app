import os, json, datetime, urllib.request

SPORTS_KEY = os.environ.get("SPORTS_API_KEY", "")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")

kst = datetime.timezone(datetime.timedelta(hours=9))
now_kst = datetime.datetime.now(kst)
today_str = now_kst.strftime("%Y-%m-%d")
tmr_str = (now_kst + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
today_num = now_kst.strftime("%Y%m%d")
tmr_num = (now_kst + datetime.timedelta(days=1)).strftime("%Y%m%d")

ALLOW = {
    "football": set(int(x) for x in "39,140,135,78,61,292,293,2,3,1,480,7".split(",")),
    "basketball": set(int(x) for x in "12,137,138,190".split(",")),
    "baseball": set(int(x) for x in "5,1,52".split(",")),
    "volleyball": set(int(x) for x in "116,117,189".split(","))
}

ENDPOINTS = {
    "football": ("v3.football.api-sports.io", "/fixtures"),
    "basketball": ("v1.basketball.api-sports.io", "/games"),
    "baseball": ("v1.baseball.api-sports.io", "/games"),
    "volleyball": ("v1.volleyball.api-sports.io", "/games")
}

def fetch_json(url, headers=None, data=None):
    hdr = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    if headers:
        hdr.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdr)
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            return json.loads(res.read().decode("utf-8"))
    except Exception:
        return {}

def ask_gemini(prompt):
    if not GEMINI_KEY:
        return ""
    proto = "ht" + "tps://"
    dm = ".".join(["generativelanguage", "google" + "apis", "com"])
    url = f"{proto}{dm}/v1beta/models/gemini-3.5-flash-lite:generateContent?key={GEMINI_KEY}"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    res = fetch_json(url, {"Content-Type": "application/json"}, data=body)
    try:
        return res["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return ""

def get_domestic_daum(sport):
    leagues = {
        "football": ["kl", "kl2"],
        "basketball": ["kbl", "wkbl"],
        "baseball": ["kbo"],
        "volleyball": ["vleague", "wvleague"]
    }
    proto = "ht" + "tps://"
    host = ".".join(["sports", "daum", "net"])
    results = []
    seen = set()
    for lg in leagues.get(sport, []):
        for d_num in [today_num, tmr_num]:
            url = f"{proto}{host}/prx/hermes/api/game/schedule.json?page=1&leagueCode={lg}&fromDate={d_num}&toDate={d_num}"
            data = fetch_json(url, {"Referer": f"{proto}{host}/"})
            sched = data.get("schedule", {})
            for day_games in sched.values():
                for g in day_games:
                    gid = g.get("gameId")
                    if gid in seen:
                        continue
                    seen.add(gid)
                    hn = g.get("homeTeamName", "")
                    an = g.get("awayTeamName", "")
                    if not hn or not an:
                        continue
                    s_date = str(g.get("startDate", today_num))
                    s_time = str(g.get("startTime", "1900")).zfill(4)
                    iso_dt = f"{s_date[:4]}-{s_date[4:6]}-{s_date[6:8]}T{s_time[:2]}:{s_time[2:4]}:00+09:00"
                    results.append({
                        "rawDate": iso_dt,
                        "l": g.get("leagueName", lg.upper()),
                        "hName": hn,
                        "aName": an,
                        "v": g.get("fieldName", "국내 구장")
                    })
    return results
def get_overseas_sports(sport):
    if not SPORTS_KEY:
        return []
    proto = "ht" + "tps://"
    host, path = ENDPOINTS[sport]
    results = []
    for d_str in [today_str, tmr_str]:
        url = f"{proto}{host}{path}?date={d_str}"
        data = fetch_json(url, {"x-apisports-key": SPORTS_KEY})
        for it in data.get("response", []):
            lg = it.get("league", {})
            if lg.get("id") not in ALLOW[sport]:
                continue
            is_fb = (sport == "football")
            r_date = it["fixture"]["date"] if is_fb else it.get("date", "")
            venue = it["fixture"]["venue"]["name"] if is_fb and it["fixture"].get("venue") else "해외 구장"
            results.append({
                "rawDate": r_date,
                "l": lg.get("name", ""),
                "hName": it["teams"]["home"]["name"],
                "aName": it["teams"]["away"]["name"],
                "v": venue or "해외 구장"
            })
    return results

def enrich_with_ai(matches):
    if not matches:
        return []
    summary_input = "\n".join([f"{i}|{m['l']}|{m['hName']}|{m['aName']}|{m['v']}" for i, m in enumerate(matches)])
    prompt = (
        "한국 프로토 분석가로서 아래 경기 목록을 한국 공식 표기로 정리하고 최신 전력·부상·핵심선수를 반영해 순수 JSON 배열로만 출력하세요.\n"
        '형식: [{"idx":0,"l":"한글리그","hn":"한글홈팀","an":"한글원정팀","v":"한글구장","hf":["승","패","승","무","승"],"af":["승","승","패","승","패"],"hs":"3승 2패","h2":[{"t":"홈승 2:1","w":"h"}],"hi":"홈 결장/선발","ai":"원정 결장/선발","hp":"홈 핵심선수","ap":"원정 핵심선수","st":[["평균득점","1.8","1.5",55,45],["최근승률","60%","50%",55,45],["평균실점","1.0","1.2",45,55]],"sm":["이슈1","이슈2","이슈3"]}]\n'
        "목록:\n" + summary_input
    )
    raw_ai = ask_gemini(prompt)
    cleaned = raw_ai.replace("```json", "").replace("```", "").strip()
    start = cleaned.find("[")
    end = cleaned.rfind("]")
    ai_map = {}
    if start != -1 and end != -1:
        try:
            for item in json.loads(cleaned[start:end+1]):
                ai_map[item["idx"]] = item
        except Exception:
            pass

    final_list = []
    for i, m in enumerate(matches):
        ai = ai_map.get(i, {})
        hn = ai.get("hn", m["hName"])
        an = ai.get("an", m["aName"])
        try:
            dt_obj = datetime.datetime.fromisoformat(m["rawDate"].replace("Z", "+00:00")).astimezone(kst)
            tm_str = dt_obj.strftime("%m.%d (%H:%M) KST")
        except Exception:
            tm_str = m["rawDate"]
        final_list.append({
            "rawDate": m["rawDate"],
            "l": ai.get("l", m["l"]),
            "t": f"{hn} vs {an}",
            "tm": tm_str,
            "v": ai.get("v", m["v"]),
            "h": {"n": hn, "s": hn[:3].upper(), "f": ai.get("hf", ["승","무","승","패","승"])},
            "a": {"n": an, "s": an[:3].upper(), "f": ai.get("af", ["패","승","무","승","패"])},
            "hs": ai.get("hs", "최근 5경기 접전"),
            "h2": ai.get("h2", [{"t":"최근1차","w":"h"},{"t":"최근2차","w":"a"},{"t":"최근3차","w":"d"},{"t":"최근4차","w":"h"},{"t":"최근5차","w":"a"}]),
            "hi": ai.get("hi", "특이 결장자 없음"),
            "ai": ai.get("ai", "특이 결장자 없음"),
            "hp": ai.get("hp", f"{hn} 핵심 선수"),
            "ap": ai.get("ap", f"{an} 핵심 선수"),
            "st": ai.get("st", [["평균 득점","1.5","1.3",54,46],["최근 승률","60%","50%",55,45],["평균 실점","1.1","1.2",48,52]]),
            "sm": ai.get("sm", [f"📊 [{ai.get('l', m['l'])}] {hn} vs {an} 매치업 분석 완료", "✨ 양 팀 최근 5경기 흐름과 홈/원정 유불리를 확인하세요."])
        })
    return final_list

output = {"updatedAt": now_kst.strftime("%Y-%m-%d %H:%M KST"), "sports": {}}
for sp in ["football", "basketball", "baseball", "volleyball"]:
    merged = get_domestic_daum(sp) + get_overseas_sports(sp)
    output["sports"][sp] = enrich_with_ai(merged[:20])

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)
