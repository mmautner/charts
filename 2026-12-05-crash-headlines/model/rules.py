"""Headline tagging rules, shared by classify.py and validate.py. See classify.py for what each tag means."""
import re

I = re.I
NOT_THE_MAKE = {
    "ford": [r"\b(whitey|francis|chris|henry|hester|harrison|rocky|tommy|gerald|robert|wendell|tom|colt|curry|duross|"
             r"wagner|david|davis|michael|betty|john|doug|glenn?|edsel|bill|jim|jerry|mike|bishop|beatties|sherrills|"
             r"shads|chadds|cobbs|niles|nixon and|president|presidents|lisa|jack|susan|steve|frank|james|william|"
             r"charles|tennessee ernie|ernie|kevin|mark|brian|jason|eric|scott|ashley|jessica|danny|gerald r\.|sheriff|island|"
             r"rowan|ray|marshall|valley|paula hoffman|goode|carl|lake|deputy|officer|sgt\.?|mayor|judge|trayvon|venus|brindley)[\s-]+fords?\b",
             r"\bford\s+(and|&)\s+\w+(\s+center)?\s+roads?\b", r"\bford rider\b",
             r"\bfords?\s+(freeway|expressway|expy|heights|road|rd|county|city|field|hall|health|hospital|cent(er|re)|park|"
             r"foundation|theat(re|er)|coppola|jr|ii|iii|ave|avenue|st|street|blvd|parkway|pkwy|bridge|island|museum|"
             r"school|elementary|high|library|airport|amphitheat\w*|idaho|arena|presidential|administration|"
             r"oldest|widow|pitcher|yankees|coach|nurse|was|who|river|lake|fund|football|basketball|baseball|"
             r"players?|team|students?|has a plan|shifts|kills argo)\b",
             r"\bford,?\s+(dies|died|dead at|\d\d,)", r"\bford's (theatre|theater)\b"],
    "dodge": [r"\b(fort|ft\.?|west|gov\.?|n\.?\s?p\.?|governor)\s+dodge\b",
              r"\bdodge\s+(county|co\b|co\.|city|center|street|st\b|park|state|road|rd\b|expressway|blvd|boulevard|"
              r"correctional|island|elementary|ave|avenue|prison|hall)",
              r"\bdodges?d?\s+(a\s+)?(bullets?|questions?|death|traffic|tornado|disaster|blame|charges?|prison|jail)",
              r"\b(narrowly|to|they|people|neighbors|residents|children|kids|family)\s+dodges?d?\b",
              r"\b(tom|bill|jamie|mary|john|james|david|robert|cole|jim|ann|wayne|eddie|ronnie)\s+dodge\b",
              r"\bdodge,?\s+(dies|died|dead at|man|woman|teen|boy|girl|store|\d\d,)\b",
              r"\b(rural|interstate)\s+dodge\b", r"\b(at|near|on|off)\s+dodge\b(?!\s+(ram|charger|challenger|durango|"
              r"pickup|truck|van|caravan|journey|dart|neon|viper|avenger|magnum|nitro|caliber|stratus|intrepid|grand))",
              r"\b\d+(st|nd|rd|th)\s+(&|and)\s+(w\.?\s+|e\.?\s+)?dodge\b",
              r"\b(eastbound|westbound|northbound|southbound|w\.?|e\.?|west|east|north|south)\s+dodge\b(?!\s+(ram|charger|challenger|durango|pickup|truck))",
              r"\b(shuts? down|closes?|out of|en)\s+dodge\b", r"\bdodge\s+(the|connection)\b", r"\bdodge-[a-z]+", r"\bdodge,\s+\w+\s+count", r"\bdodge\s+(&|and)\s+(\d+(st|nd|rd|th)|fort|[a-z]+ (st|ave|rd))\b"],
    "ram": [r"^(?!.*\b(dodge ram|ram (truck|trucks|pickup|pickups|1500|2500|3500|promaster|van|trx|rebel)|"
            r"(his|her|a|the|black|white|red|silver|gray|grey|blue|stolen) ram)\b).*$"],
    "honda": [r"\b(la|laguna|bahia)\s+honda\b", r"\bhonda\s+(dirt ?bike|motorcycle|motorbike|junior cup|scooter)\b", r"\bhonda\s+(cent(er|re)|classic|point|park|field|arena)\b"],
    "toyota": [r"\btoyota\s+(cent(er|re)|arena|stadium|field|park|theat(er|re)|amphitheat\w*|music|500|400|owners 400)\b",
               r"\btoyota (founder|family|boshoku|research|employee)", r"founder['’]s son", r"\bdaihatsu\b",
               r"\bgulf states toyota\b", r"\bnear (the )?toyota\b"],
    "nissan": [r"\bnissan\s+(stadium|pavilion|drive|of)\b", r"\bbought a nissan\b", r"\bdatsun\b"],
    "chevrolet": [r"\bchevy\s+chase\b", r"\b(louis)\s+chevrolet\b", r"\bchevrolet\s+(cent(er|re)|field|park)\b"],
    "kia": [r"\bkia\s+(forum|cent(er|re)|oval|arena)\b", r"\b(idf|soldier|reservist|marine|army|troops?)\b.*\bkia\b"],
    "gmc": [r"\bgmc\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday|morning|evening|news|tournament)\b"],
    "volkswagen": [r"\bvw\s+independent\b",   # Van Wert, Ohio: "VW man", "VW woman" are residents
                   r"\bvw\s+(man|woman|men|women|teen|boy|girl|couple|resident|native|family|student|motorcycle|youth)\b",
                   r"\b(at|for)\s+volkswagen\b"],
    "chrysler": [r"\bchrysler\s+(village|building|hall|museum)\b"],
    "buick": [r"\bbuick\s+(open|invitational|championship)\b"],
    "subaru": [r"\bsubaru\s+(parking|canada|collision|of america|park)\b"],
    "hyundai": [r"\bhyundai\s+(boulevard|blvd|site|motor['’]s|mobis)\b", r"\binterstate hyundai\b", r"\bbrand campaign\b",
                r"\bhyundai ad\b", r"\bwreck site\b"],
    "porsche": [r"\b(ferdinand|ferry|wolfgang)\s+porsche\b", r"\bporsche\s+(family|museum|design)\b"],
    "ferrari": [r"\b(enzo|beatrice|piero|athletes?)\s+ferrari\b", r"\bferrari,\s+\w+\s+(injured|hurt)\b"],
    "tesla": [r"\bnikola\s+tesla\b", r"\btesla\s+(coil|tower)\b", r"\btesla dies\b", r"\bbattery died\b",
              r"\bbitcoin|crypto\w*\b", r"\bstruck (a |\$)\S*\s*(deal|agreement)", r"\b(avoids?|avoided) an? .{0,30}collision"],
}
GENERAL = [
    ("not_a_crash", r"\bnears? (a )?crash|\bnearly crashed\b|\bprices? (continues? to )?crash|\bprice crash|\bstruck down by\b|"
                    r"\bnft\b|\bcrypto\w*|\baltercation\b|\bcharging station\b|\bappears dead\b|\bin 1974\b|\bd\.i\.y\.|"
                    r"\battendant\b|\boil change\b|\bdead of the\b|\b(tells|told) (the )?u\.?s\.? of\b|\bcrash probes\b"),
    ("roundup", r"\b(wldy|wjbl)\b|\bnews \d+-\d+-\d+|\bmorning (briefing|audio update)\b|\bheadlines:|"
                r"\breaders sound off\b|\bletters?:|\bopinion:|\beditorial\b"),
    ("motor_racing", r"\b(f1|formula (one|1)|grand prix|gp\b|le mans|leclerc|vettel|verstappen|"
                     r"lauda|motor[- ]racing|motorcycling|qualifying|pole position|on pole|scuderia|nascar|indycar|indy 500|"
                     r"daytona 500|motogp|supercross|rally car|raceway|speedway|pit lane|race car driver|racing driver|"
                     r"drag strip|skier|ski|world rally|rally championship|drag racing|funny car|john force)\b"),
    ("not_road", r"\b(adam driver|michael mann|mann['’]s|lego|box office|film festival|audience|netflix|"
                 r"plant|factory|metaplant|assembly line|mobis|forklift|tornado|hurricane|plane|planes|airplane|helicopter|"
                 r"snorkel\w*|autoworkers|(gm|ford|toyota|honda|nissan|hyundai|kia|tesla|vw|volkswagen|chevy|chevrolet|dodge|jeep|chrysler|subaru|buick|gmc|porsche|ferrari|lamborghini) (employees?|workers?)|(factory|plant) workers?)\b"),
    ("recall", r"\brecall(s|ed|ing)?\b|\bair ?bags?\b|\btakata\b"),
    ("crash_test", r"crash[- ]test\w*|crash safety|collision test|\biihs\b|crash ratings?|safety ratings?|top safety pick|insurance institute"),
    ("investigation", r"\b(nhtsa|ntsb|national highway traffic safety|safety board|safety regulators?|federal|feds|"
                      r"auto safety regulators?|auto safety agency|safety agency|the fed['’]s attention|u\.?s\.? (safety )?(agency|regulators?|officials)|"
                      r"u\.?s\.? (probes?|investigat\w*|opens|expands|closes|upgrades|escalates|launches)|"
                      r"(opens|launches|expands|closes|upgrades) (probe|investigation)|regulators?)\b"),
    ("business", r"\b(stocks?|shares|investors?|earnings|profits?|revenue|quarterly|sales|market cap|valuation|"
                 r"wall street|nasdaq|nyse|otc|price target|analysts?|ceo|executive|exec|chairman|merger|"
                 r"renault|ghosn|fiat chrysler|stellantis|layoffs|uaw|tariffs?|dealers?|dealerships?|founder|owner of|salesman|president of|"
                 r"collision (cent(er|re)|parts|engineering|website|repair)|ad campaign)\b"),
    ("product", r"\b(isn['’]t|aren['’]t) dead\b|\bofficially (dead|dies)\b|\bdead yet\b|\bdies after 20\d\d\b|"
                r"\bdead this year\b|\bis dead, but\b|\bdead in the us\b|\bkills? (off|physical|rumors)\b|\bkilled off\b|"
                r"\b(gm|ford|toyota|honda|nissan|hyundai|kia|tesla|vw|volkswagen|chevy|chevrolet|dodge|jeep|chrysler|subaru|buick|gmc|porsche|ferrari|lamborghini) kills (some|its|radar|rivian|electric|ev|plans?|deal|model|production|trims?|the (chevy|bolt|"
                r"impala|fiesta|focus|fusion|model|suv|sedan|car|brand|program|project))\b|\bkilled the (gm|ford|toyota|honda|nissan|hyundai|kia|tesla|vw|volkswagen|chevy|chevrolet|dodge|jeep|chrysler|subaru|buick|gmc|porsche|ferrari|lamborghini)\b|"
                r"\bdiscontinu\w+|\bname is dead\b|\bdead last\b"),
    ("many_crashes", r"(\d+(\.\d+)?\s?% of\b|\bpercent of\b|\b(hundreds|dozens|thousands) of\b|\b\d{2,} (crashes|deaths|"
                     r"collisions)\b|\bcrashes (linked|tied)\b|\bdata (shows?|reveals?)\b|\bstudy\b|\breport (finds|shows)\b|"
                     r"\bstatistics\b|\bspate of\b|\bexperts?\b)"),
    ("not_a_crash", r"^(?!.*\b(crash\w*|collision\w*|collid\w*|struck|wreck\w*|hit|hits|run over|ran over|plow\w*|"
                    r"slam\w*|rollover|flip\w*|overturn\w*|veer\w*|swerv\w*|smash\w*|rams?|rammed)\b)"
                    r".*\b(shot|shoot\w*|gunfire|gunman|stab\w*|found dead|body found|bodies found|homicide|murder\w*|"
                    r"overdose|fire|dies at \d+|died at \d+|dead at \d+|distress)\b"),
    ("abroad", r"\b(australia\w*|sydney|india|hyderabad|pune|mumbai|delhi|china|chinese|beijing|shanghai|"
               r"thai\w*|japan\w*|tokyo|olympic village|paralympic\w*|(?<!new )mexico(?! restaurant)|canada|ontario|toronto|quebec|"
               r"germany|berlin|munich|britain|british|england|scotland|ireland|france|royal mail|eastern freeway|"
               r"spain|barcelona|madrid|(?<!little )italy|milan|israel\w*|ukrain\w*|russia\w*|"
               r"south korea|seoul|brazil\w*|dubai|saudi|norway|netherlands|amsterdam|monaco|switzerland|"
               r"philippines|vietnam|indonesia|pakistan|nigeria|south africa|new zealand)\b"),
]
# Lawsuits are business unless the headline names one crash (a singular crash word) or a death or injury in one.
SINGLE = r"\b(crash|crashed|collision|wreck|fatal|deadly)\b"
LAWSUIT = r"\b(sues?|sued|lawsuits?|suit|settles?|settlement|class action|verdict|jury|trial)\b"
SPECIFIC = r"\b(killed|kills|death of|died|dies|man['’]s|woman['’]s|teen['’]?s?|family|widow|mother|father|son|daughter|" \
           r"driver['’]s|victim\w*|injur\w*|paralyz\w*)\b"


def tag(make, title):
    t = title or ""
    for p in NOT_THE_MAKE.get("tesla" if make == "cybertruck" else make, []):
        if re.search(p, t, I):
            return "not_the_make"
    lawsuit = re.search(LAWSUIT, t, I)
    if lawsuit and not (re.search(SPECIFIC, t, I) or re.search(SINGLE, t, I)):
        return "business"
    for name, p in GENERAL:
        if lawsuit and name in ("business", "many_crashes"):
            continue  # a lawsuit over one crash stays a crash story
        if re.search(p, t, I):
            return name
    return "crash"


def norm(t):
    t = re.split(r"\s+[|–—-]\s+(?=[^|–—-]{0,40}$)", t or "")[0]      # drop a trailing " - Outlet"
    t = re.sub(r"[‘’'`\"“”]", "", t.lower())
    return frozenset(w for w in re.findall(r"[a-z0-9]+", t) if len(w) > 2)
