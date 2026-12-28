// Words that may stand next to a part number without changing which part it is. This one list is
// read by the browser rules and by ghateyab/qualify.py, so keep the braces valid JSON.
//
// kinds: what sort of thing the item is. Two descriptions that name different kinds are never the
//        same part.
// usual: a description may leave the kind out only when the other one names something this
//        manufacturer is known for. «SKF 6205» is a bearing, so «فیلتر SKF 6205» is not the same part.
// places: where the part is used. They count as places only after the number: in «پمپ GRUNDFOS CR10»
//         the pump is the item itself.
// asking: extra words allowed in a purchase request, where they are about the order and not the part.
// Any other word is treated as something that might change the part, and blocks an automatic merge.
const VOCAB = {
  "kinds": {
    "bearing": ["بلبرینگ", "رولبرینگ", "یاتاقان", "BRG", "BEARING", "BALL BEARING", "KUGELLAGER", "RODAMIENTO"],
    "contactor": ["کنتاکتور", "CONTACTOR", "SCHÜTZ"],
    "belt": ["تسمه", "V BELT", "BELT", "KEILRIEMEN", "CORREA"],
    "chain": ["زنجیر", "CHAIN"],
    "cylinder": ["سیلندر", "سیلندر پنوماتیک", "جک", "جک پنوماتیک", "CYLINDER", "ZYLINDER", "CILINDRO", "CILINDRO NEUMÁTICO"],
    "filter": ["فیلتر", "المنت فیلتر", "فیلتر المنت", "المنت", "فیلتر هیدرولیک", "FILTER", "FILTER ELEMENT", "FILTERELEMENT", "ELEMENTO FILTRANTE", "FILTRO", "FILTRO HIDRÁULICO"],
    "drive": ["درایو", "اینورتر", "DRIVE", "INVERTER", "FREQUENZUMRICHTER", "VARIADOR"],
    "photo sensor": ["سنسور چشمی", "چشمی", "PHOTO SENSOR"],
    "proximity sensor": ["سنسور القایی", "PROXIMITY SENSOR", "SENSOR INDUCTIVO"],
    "sensor": ["سنسور", "SENSOR"],
    "breaker": ["کلید حرارتی", "بریکر موتوری", "بریکر", "MPCB"],
    "seal": ["مکانیکال سیل", "سیل مکانیکی", "آب بند مکانیکی", "آب بند", "MECH SEAL", "MECHANICAL SEAL", "CIERRE MECÁNICO"],
    "plc": ["پی ال سی", "ماژول PLC", "ماژول", "سی پی یو", "PLC CPU", "CPU PLC", "PLC", "CPU"]
  },
  "usual": {
    "SKF": ["bearing"], "FAG": ["bearing"], "INA": ["bearing"], "NSK": ["bearing"], "NTN": ["bearing"], "Koyo": ["bearing"], "Timken": ["bearing"],
    "Siemens": ["contactor", "breaker", "plc"], "Schneider": ["contactor"], "Danfoss": ["drive"], "Festo": ["cylinder"],
    "Omron": ["sensor", "photo sensor", "proximity sensor"], "Sick": ["sensor", "photo sensor"],
    "Burgmann": ["seal"], "Hydac": ["filter"], "Optibelt": ["belt"], "Renold": ["chain"]
  },
  "places": ["پمپ آب", "پمپ شربت", "کمپرسور هوا", "PUMPE", "BOMBA", "گیربکس", "اکسترودر", "الکتروموتور", "موتور پمپ", "هوا ساز", "پرس", "خط", "تونل پخت", "پرکن", "کمپرسور", "دیگ بخار", "تصفیه خانه", "بسته بندی", "تابلو", "نوار نقاله",
    "پمپ", "میکسر", "چیلر", "CONVEYOR", "MIXER", "PUMP", "COMPRESSOR", "LINE", "PRESSE", "CUADRO", "COMPRESOR", "MEZCLADORA"],
  "asking": ["جایگزین درایو سوخته", "خط جدید", "جایگزین", "عدد", "نوع", "برای"]
};
if (typeof module === "object" && module.exports) module.exports = VOCAB;
