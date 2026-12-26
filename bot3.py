import json, os, telebot, asyncio
from telebot import types
from playwright.async_api import async_playwright
import google.generativeai as genai

TOKEN = "9052387133:AAEo0QwaGP38XaLKVO1KhazJlv2hP1rgZmc"
ADMIN_ID = 5816094514
CHANNEL_USERNAME = "@BOTQUREO"
GROUP_USERNAME = "@QUREOBOT01GROUP"
DEV_USERNAME = "https://t.me/Abdokhalil09"
WHATSAPP_URL = "https://wa.me/201287058193"

bot = telebot.TeleBot(TOKEN)
BOT_USERNAME = bot.get_me().username
DB_FILE = "database.json"

GEMINI_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_KEY:
    genai.configure(api_key=GEMINI_KEY)
    model = genai.GenerativeModel("gemini-2.5-flash")
else:
    model = None

PLATFORMS = {
    "qureo": "https://me-portal.qureo.education/login",
    "sprix": "https://spx-learning-square.com",
    "tofas": "https://sprixportal.jp"
}

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f: return json.load(f)
    return {"users": {}, "banned": []}

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)

db = load_db()
if "banned" not in db: db["banned"] = []
user_states, admin_states = {}, {}

def get_user(uid, user_obj=None):
    s = str(uid)
    name = user_obj.first_name if user_obj else None
    uname = f"@{user_obj.username}" if (user_obj and user_obj.username) else None
    if s not in db["users"]:
        db["users"][s] = {"name": name or f"مستخدم {s}", "username": uname or "بدون يوزر", "chances": 0, "refs": 0, "grade": "", "edu": "", "sub": "", "code": "", "cost": 1, "platform": "qureo"}
        save_db(db)
    elif user_obj:
        changed = False
        if name and db["users"][s].get("name") != name: db["users"][s]["name"] = name; changed = True
        new_un = uname or "بدون يوزر"
        if db["users"][s].get("username") != new_un: db["users"][s]["username"] = new_un; changed = True
        if changed: save_db(db)
    if int(uid) == ADMIN_ID: db["users"][s]["chances"] = 999999
    return db["users"][s]

def is_banned(uid): return str(uid) in db["banned"]

def is_subscribed(uid):
    try:
        ch = bot.get_chat_member(CHANNEL_USERNAME, uid).status in ["member", "administrator", "creator"]
        gr = bot.get_chat_member(GROUP_USERNAME, uid).status in ["member", "administrator", "creator"]
        return ch and gr
    except Exception as e:
        print(f"خطأ في التحقق من الاشتراك: {e}")
        return False

async def solve_platform(student_code, password, platform_url, chat_id=None, message_id=None, subject="js"):
    def update_status(text):
        if chat_id and message_id:
            try:
                bot.edit_message_text(text, chat_id, message_id, parse_mode="Markdown")
            except Exception:
                pass

    if not model:
        return "❌ مفتاح Gemini مش متظبط."

    update_status("⏳ **جاري تشغيل المتصفح...**")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"])
        try:
            page = await browser.new_page()
            
            update_status(f"🌐 **جاري فتح المنصة:**\n`{platform_url}`")
            await page.goto(platform_url, wait_until="networkidle")
            await page.wait_for_timeout(2000)

            # === طباعة محتوى الصفحة في الـ Logs ===
            try:
                body = await page.inner_text("body")
                print("=== PAGE CONTENT (BEFORE CLICK) ===")
                print(body[:2000])
                print("=== END PAGE CONTENT ===")
            except Exception as e:
                print("Failed to get body:", e)

            # 1. الضغط على زرار Learning Login بأي طريقة
            try:
                update_status("🚪 **جاري اختيار بوابة التعلم...**")
                for selector in ['a:has-text("Learning Login")', 'button:has-text("Learning Login")', 'div:has-text("Learning Login")', 'span:has-text("Learning Login")', 'text=Learning Login']:
                    try:
                        el = await page.query_selector(selector)
                        if el:
                            await el.click()
                            await page.wait_for_timeout(2000)
                            break
                    except Exception:
                        pass
                inputs = await page.query_selector_all('input')
                if not inputs:
                    await page.evaluate('''() => {
                        const all = Array.from(document.querySelectorAll('*'));
                        const target = all.find(el => (el.innerText || "").includes("Learning Login"));
                        if (target) target.click();
                    }''')
                    await page.wait_for_timeout(2000)
            except Exception as e:
                print("Learning btn error:", e)

            # === طباعة محتوى الصفحة بعد الضغط ===
            try:
                body2 = await page.inner_text("body")
                print("=== PAGE CONTENT (AFTER CLICK) ===")
                print(body2[:2000])
                print("=== END PAGE CONTENT 2 ===")
            except Exception as e:
                print("Failed to get body2:", e)

            # 2. استنى صفحة اللوجين تظهر
            await page.wait_for_timeout(2000)

            # 3. أدخل الكود والباسورد
            update_status("🔑 **جاري إدخال الكود والباسورد...**")
            await page.wait_for_selector('input', timeout=15000)
            inputs = await page.query_selector_all('input')
            text_inputs = [i for i in inputs if (await i.get_attribute('type')) in [None, 'text', 'email', 'number']]
            pass_inputs = [i for i in inputs if (await i.get_attribute('type')) == 'password']

            if text_inputs:
                await text_inputs[0].fill(student_code)
            if pass_inputs:
                await pass_inputs[0].fill(password)

            # 4. اضغط على زرار Login
            update_status("🚪 **جاري الضغط على زر الدخول...**")
            await page.click('button:has-text("Login"), button:has-text("تسجيل الدخول"), button[type="submit"]')
            await page.wait_for_load_state("networkidle")
            await page.wait_for_timeout(4000)

            # 5. اختيار المادة (JavaScript / Python)
            update_status("📚 **جاري اختيار المادة...**")
            try:
                if subject == "py":
                    await page.evaluate('''() => {
                        const elements = Array.from(document.querySelectorAll('div, a, button, span'));
                        const target = elements.find(el => (el.innerText || "").includes("Python"));
                        if (target) target.click();
                    }''')
                else:
                    await page.evaluate('''() => {
                        const elements = Array.from(document.querySelectorAll('div, a, button, span'));
                        const target = elements.find(el => (el.innerText || "").includes("JavaScript"));
                        if (target) target.click();
                    }''')
                await page.wait_for_load_state("networkidle")
                await page.wait_for_timeout(3000)
            except Exception as e:
                print("Subject btn error:", e)

            # 6. بدء الدرس
            update_status("📖 **جاري فتح الدرس...**")
            try:
                await page.evaluate('''() => {
                    const elements = Array.from(document.querySelectorAll('button, a, div, span'));
                    const target = elements.find(el => (el.innerText || "").includes("ابدأ"));
                    if (target) target.click();
                }''')
                await page.wait_for_load_state("networkidle")
                await page.wait_for_timeout(3000)
            except Exception as e:
                print("Start btn error:", e)

            # 7. حلقة حل الأسئلة
            solved = 0
            for attempt in range(30):
                await page.wait_for_timeout(2500)
                update_status(f"🔄 **جاري فحص الصفحة...**\n✅ تم حل: **{solved}** سؤال")

                body_text = await page.inner_text("body")
                prompt = f"أجب عن السؤال التالي بإجابة قصيرة فقط بدون شرح:\n{body_text[-1500:]}"
                resp = await asyncio.to_thread(model.generate_content, prompt)
                answer = resp.text.strip()

                code_el = await page.query_selector('textarea, .code-editor, [class*="code"], input[type="text"]')
                if code_el:
                    await code_el.fill(answer)
                    submit = await page.query_selector('button:has-text("تشغيل الكود"), button:has-text("تنفيذ"), button:has-text("تأكيد"), button:has-text("Submit"), button[type="submit"]')
                    if submit:
                        await submit.click()
                        solved += 1
                        update_status(f"✅ **تم إرسال الإجابة رقم {solved}!**")
                        await page.wait_for_timeout(2000)
                        continue
                break

            return f"✅ **خلصت الجلسة!**\nتم حل **{solved}** سؤال على Qureo Learning."
        except Exception as e:
            # حفظ لقطة شاشة عند الخطأ
            try:
                await page.screenshot(path="error_screen.png")
                print("Screenshot saved as error_screen.png")
            except Exception as e2:
                print("Failed to save screenshot:", e2)
            return f"❌ **خطأ أثناء الحل:**\n`{e}`"
        finally:
            await browser.close()

def main_menu():
    m = types.InlineKeyboardMarkup(row_width=2)
    m.add(
        types.InlineKeyboardButton("🎓 أولى باكالوريا", callback_data="grade_1"),
        types.InlineKeyboardButton("🎓 تانية باكالوريا", callback_data="grade_2"),
        types.InlineKeyboardButton("👤 حسابي", callback_data="my_account"),
        types.InlineKeyboardButton("📝 امتحان توفاس", callback_data="exam_tofas"),
        types.InlineKeyboardButton("💰 رصيد", callback_data="my_balance"),
        types.InlineKeyboardButton("📢 ادع صحابك", callback_data="invite_friends")
    )
    m.add(
        types.InlineKeyboardButton("👨‍💻 المطور", url=DEV_USERNAME),
        types.InlineKeyboardButton("💬 واتساب", url=WHATSAPP_URL)
    )
    return m

def admin_menu():
    m = types.InlineKeyboardMarkup(row_width=2)
    m.add(
        types.InlineKeyboardButton("👥 المستخدمين", callback_data="adm_users"),
        types.InlineKeyboardButton("📊 الإحصائيات", callback_data="adm_stats"),
        types.InlineKeyboardButton("➕ شحن نقط", callback_data="adm_add_pts"),
        types.InlineKeyboardButton("➖ خصم نقط", callback_data="adm_sub_pts"),
        types.InlineKeyboardButton("🚫 حظر مستخدم", callback_data="adm_ban"),
        types.InlineKeyboardButton("✅ فك حظر", callback_data="adm_unban")
    )
    m.add(types.InlineKeyboardButton("📢 إذاعة للكل", callback_data="adm_broadcast"))
    return m

def users_list_menu(action="view"):
    m = types.InlineKeyboardMarkup(row_width=1)
    for uid, info in list(db["users"].items())[-30:]:
        u_name = info.get("name", f"مستخدم {uid}")
        u_user = info.get("username", "بدون يوزر")
        pts = "♾️" if int(uid) == ADMIN_ID else f"{info.get('chances', 0)}"
        m.add(types.InlineKeyboardButton(f"👤 {u_name} ({u_user}) | {pts}", callback_data=f"selu_{action}_{uid}"))
    m.add(types.InlineKeyboardButton("🔙 رجوع للوحة الأدمن", callback_data="adm_back"))
    return m

def edu_menu(g):
    m = types.InlineKeyboardMarkup(row_width=2)
    m.add(
        types.InlineKeyboardButton("🏫 حكومي", callback_data=f"edu_{g}_gov"),
        types.InlineKeyboardButton("🕌 أزهر", callback_data=f"edu_{g}_azhar"),
        types.InlineKeyboardButton("🌐 لغات", callback_data=f"edu_{g}_lang"),
        types.InlineKeyboardButton("🛠️ فني", callback_data=f"edu_{g}_tech")
    )
    m.add(types.InlineKeyboardButton("🔙 رجوع", callback_data="back_main"))
    return m

def sub_menu(g, e):
    m = types.InlineKeyboardMarkup(row_width=1)
    m.add(types.InlineKeyboardButton("📜 جافا اسكربت", callback_data=f"sub_{g}_{e}_js"))
    if g == "grade_2":
        m.add(
            types.InlineKeyboardButton("💰 ثقافة مالية", callback_data=f"sub_{g}_{e}_fin"),
            types.InlineKeyboardButton("🐍 بايثون", callback_data=f"sub_{g}_{e}_py"),
            types.InlineKeyboardButton("📚 كل المواد", callback_data=f"sub_{g}_{e}_all")
        )
    m.add(types.InlineKeyboardButton("🔙 رجوع", callback_data=g))
    return m

def back_btn():
    m = types.InlineKeyboardMarkup()
    m.add(types.InlineKeyboardButton("🔙 رجوع للقائمة الرئيسية", callback_data="back_main"))
    return m

@bot.message_handler(commands=["admin"])
def open_admin(m):
    if m.from_user.id == ADMIN_ID:
        admin_states.pop(ADMIN_ID, None)
        bot.send_message(m.chat.id, "⚙️ **لوحة تحكم الأدمن:**", parse_mode="Markdown", reply_markup=admin_menu())

@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_") or c.data.startswith("selu_"))
def adm_callbacks(c):
    if c.from_user.id != ADMIN_ID: return
    if c.data == "adm_back":
        admin_states.pop(ADMIN_ID, None)
        bot.edit_message_text("⚙️ **لوحة تحكم الأدمن:**", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=admin_menu())
    elif c.data == "adm_users":
        if not db["users"]: return bot.answer_callback_query(c.id, "لا يوجد مستخدمون بعد!", show_alert=True)
        bot.edit_message_text(f"👥 **قائمة المستخدمين ({len(db['users'])}):**\nاضغط على أي مستخدم للتحكم في حسابه:", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=users_list_menu("view"))
    elif c.data == "adm_stats":
        bot.edit_message_text(f"📊 **الإحصائيات:**\n👥 الطلاب: **{len(db['users'])}**\n🚫 المحظورين: **{len(db['banned'])}**", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=admin_menu())
    elif c.data in ["adm_add_pts", "adm_sub_pts"]:
        if not db["users"]: return bot.answer_callback_query(c.id, "لا يوجد مستخدمون بعد!", show_alert=True)
        act = "add" if c.data == "adm_add_pts" else "sub"
        bot.edit_message_text(f"👥 **اختر الطالب:**", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=users_list_menu(act))
    elif c.data.startswith("selu_"):
        _, act, tid = c.data.split("_")
        u = get_user(tid)
        if act == "view":
            mk = types.InlineKeyboardMarkup(row_width=2)
            mk.add(
                types.InlineKeyboardButton("➕ شحن نقط", callback_data=f"selu_add_{tid}"),
                types.InlineKeyboardButton("➖ خصم نقط", callback_data=f"selu_sub_{tid}"),
                types.InlineKeyboardButton("🔙 رجوع للمستخدمين", callback_data="adm_users")
            )
            pts_str = "لا نهائي ♾️" if int(tid) == ADMIN_ID else f"{u.get('chances', 0)} نقطة"
            info = f"👤 **بيانات المستخدم:**\n\n📛 الاسم: **{u.get('name')}**\n🔗 اليوزر: {u.get('username', 'بدون يوزر')}\n🆔 الآيدي: `{tid}`\n💰 الرصيد: **{pts_str}**\n🔢 كود الطالب: `{u.get('code') or 'غير مسجل'}`"
            return bot.edit_message_text(info, c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=mk)
        admin_states[ADMIN_ID] = {"step": "wait_pts", "act": act, "tid": tid}
        txt = "إضافتها" if act == "add" else "خصمها"
        bot.send_message(c.message.chat.id, f"👤 الطالب: **{u.get('name')}** ({u.get('username', '')})\n💰 كم **عدد النقط** التي تريد {txt}؟", parse_mode="Markdown")
    elif c.data in ["adm_ban", "adm_unban"]:
        admin_states[ADMIN_ID] = {"step": "wait_ban", "act": "ban" if c.data == "adm_ban" else "unban"}
        bot.send_message(c.message.chat.id, "🆔 أرسل **آيدي المستخدم (ID)**:", parse_mode="Markdown")
    elif c.data == "adm_broadcast":
        admin_states[ADMIN_ID] = {"step": "wait_msg"}
        bot.send_message(c.message.chat.id, "📢 أرسل **نص الرسالة** للجميع:", parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.from_user.id in admin_states)
def adm_inputs(m):
    st = admin_states.get(ADMIN_ID)
    if st["step"] == "wait_pts":
        if not m.text.isdigit(): return bot.send_message(m.chat.id, "⚠️ أرقام فقط:")
        tid, pts, u = st["tid"], int(m.text), get_user(st["tid"])
        if st["act"] == "add":
            u["chances"] += pts
            r_msg, u_msg = f"✅ تم شحن **{pts} نقطة** لـ **{u.get('name')}**.", f"🎁 **تم شحن حسابك بـ {pts} نقطة!**\nرصيدك الحالي: **{u['chances']} نقطة**"
        else:
            u["chances"] = max(0, u["chances"] - pts)
            r_msg, u_msg = f"✅ تم خصم **{pts} نقطة** من **{u.get('name')}**.", f"⚠️ **تم خصم {pts} نقطة من رصيدك.**\nرصيدك الحالي: **{u['chances']} نقطة**"
        save_db(db); del admin_states[ADMIN_ID]
        bot.send_message(m.chat.id, f"{r_msg}\nرصيده الحالي: **{u['chances']} نقطة**", parse_mode="Markdown", reply_markup=admin_menu())
        try: bot.send_message(int(tid), u_msg, parse_mode="Markdown")
        except Exception: pass
    elif st["step"] == "wait_ban":
        if not m.text.isdigit(): return bot.send_message(m.chat.id, "⚠️ أرقام فقط:")
        tid = m.text
        if st["act"] == "ban":
            if tid not in db["banned"]: db["banned"].append(tid)
            msg = f"🚫 تم حظر `{tid}`."
        else:
            if tid in db["banned"]: db["banned"].remove(tid)
            msg = f"✅ تم فك حظر `{tid}`."
        save_db(db); del admin_states[ADMIN_ID]
        bot.send_message(m.chat.id, msg, parse_mode="Markdown", reply_markup=admin_menu())
    elif st["step"] == "wait_msg":
        del admin_states[ADMIN_ID]; s, f = 0, 0
        for uid in list(db["users"].keys()):
            if uid not in db["banned"]:
                try: bot.send_message(int(uid), m.text); s += 1
                except Exception: f += 1
        bot.send_message(m.chat.id, f"✅ تمت الإذاعة! (وصلت: {s} | فشلت: {f})", reply_markup=admin_menu())

@bot.message_handler(commands=["start"])
def start_cmd(m):
    uid = m.from_user.id
    if is_banned(uid): return
    s_uid, is_new = str(uid), str(uid) not in db["users"]
    u = get_user(uid, m.from_user)
    bal_txt = "لا نهائي ♾️" if uid == ADMIN_ID else f"{u['chances']} نقطة"
    if is_new:
        args = m.text.split()
        if len(args) > 1 and args[1].isdigit() and args[1] != s_uid and args[1] in db["users"]:
            inv = get_user(args[1]); inv["refs"] += 1; save_db(db)
            try: bot.send_message(int(args[1]), f"🎉 سجل شخص جديد من رابطك! (دعواتك: {inv['refs']})")
            except Exception: pass
        bot.send_message(ADMIN_ID, f"🔔 **مستخدم جديد:** {u['name']} ({u['username']}) | `{uid}`\n📊 الإجمالي: {len(db['users'])}", parse_mode="Markdown")
    if not is_subscribed(uid):
        mk = types.InlineKeyboardMarkup(row_width=1)
        mk.add(
            types.InlineKeyboardButton("اشترك في القناة 📢", url=f"https://t.me/{CHANNEL_USERNAME.replace('@','')}"),
            types.InlineKeyboardButton("انضم للجروب 👥", url=f"https://t.me/{GROUP_USERNAME.replace('@','')}"),
            types.InlineKeyboardButton("تم الاشتراك ✅", callback_data="check_sub")
        )
        return bot.send_message(m.chat.id, "⚠️ اشترك في القناة وانضم للجروب أولاً:", reply_markup=mk)

    bot.send_message(m.chat.id, f"أهلاً بك! 🎓\n💰 رصيدك: **{bal_txt}**\n\nاختر القسم:", parse_mode="Markdown", reply_markup=main_menu())

@bot.callback_query_handler(func=lambda c: True)
def main_callbacks(c):
    uid = c.from_user.id
    if is_banned(uid): return
    u = get_user(uid, c.from_user)
    bal_txt = "لا نهائي ♾️" if uid == ADMIN_ID else f"{u['chances']} نقطة"
    edus = {"gov": "حكومي", "azhar": "أزهر", "lang": "لغات", "tech": "فني"}
    subs = {"js": "جافا اسكربت", "fin": "ثقافة مالية", "py": "بايثون", "all": "كل المواد"}
    prices_txt = "📋 **نظام النقط والأسعار:**\n💵 سعر النقطة الواحدة: **50 جنيه**\n\n🔹 المادة الواحدة: **1 نقطة** (50 جنيه)\n📚 كل المواد: **3 نقط** (100 جنيه)"

    if c.data == "check_sub":
        if is_subscribed(uid):
            bot.delete_message(c.message.chat.id, c.message.message_id)
            bot.send_message(c.message.chat.id, f"✅ تم التحقق! رصيدك: **{bal_txt}**", parse_mode="Markdown", reply_markup=main_menu())
        else: bot.answer_callback_query(c.id, "❌ لم تشترك بعد!", show_alert=True)
    elif c.data == "back_main":
        user_states.pop(uid, None)
        bot.edit_message_text(f"القائمة الرئيسية 🎓\n💰 رصيدك: **{bal_txt}**", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=main_menu())
    elif c.data == "my_balance":
        mk = types.InlineKeyboardMarkup(row_width=1)
        mk.add(
            types.InlineKeyboardButton("👨‍💻 شحن نقط من المطور (تليجرام)", url=DEV_USERNAME),
            types.InlineKeyboardButton("💬 شحن عبر واتساب", url=WHATSAPP_URL),
            types.InlineKeyboardButton("🔙 رجوع", callback_data="back_main")
        )
        bot.edit_message_text(f"💰 **رصيدك الحالي:** **{bal_txt}**\n\n{prices_txt}", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=mk)
    elif c.data in ["grade_1", "grade_2"]:
        g_name = "أولى باكالوريا" if c.data == "grade_1" else "تانية باكالوريا"
        bot.edit_message_text(f"🎓 **{g_name}**\nاختر نوع التعليم:", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=edu_menu(c.data))
    elif c.data.startswith("edu_"):
        p = c.data.split("_"); g_code, e_code = f"{p[1]}_{p[2]}", p[3]
        g_name = "أولى باكالوريا" if g_code == "grade_1" else "تانية باكالوريا"
        bot.edit_message_text(f"🎓 **{g_name} ({edus.get(e_code,'')})**\nاختر المادة:", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=sub_menu(g_code, e_code))
    elif c.data.startswith("sub_grade_") or c.data == "exam_tofas":
        cost = 3 if c.data.endswith("_all") else 1
        if u["chances"] < cost and uid != ADMIN_ID:
            mk = types.InlineKeyboardMarkup(row_width=1)
            mk.add(
                types.InlineKeyboardButton("👨‍💻 شحن نقط من المطور (تليجرام)", url=DEV_USERNAME),
                types.InlineKeyboardButton("💬 شحن عبر واتساب", url=WHATSAPP_URL),
                types.InlineKeyboardButton("🔙 رجوع", callback_data="back_main")
            )
            return bot.edit_message_text(f"❌ **لا يوجد رصيد كافٍ!** (رصيدك: {u['chances']} نقطة)\n\n{prices_txt}\n\nتواصل مع المطور لشحن النقط:", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=mk)
        if c.data == "exam_tofas": u["grade"], u["edu"], u["sub"], t = "امتحان توفاس", "", "", "امتحان توفاس"
        else:
            p = c.data.split("_")
            u["grade"] = "أولى باكالوريا" if p[2] == "1" else "تانية باكالوريا"
            u["edu"], u["sub"] = edus.get(p[3], ""), subs.get(p[4], "")
            t = f"{u['grade']} ({u['edu']}) - {u['sub']}"
        u["cost"] = cost; save_db(db); user_states[uid] = "wait_code"
        bot.edit_message_text(f"✅ تم اختيار: **{t}** (التكلفة: {cost} نقطة)\n📝 أرسل الآن **كود الطالب**:", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=back_btn())
    elif c.data == "my_account":
        d = u["grade"] or "غير محدد"
        if u["edu"]: d += f" ({u['edu']})"
        if u["sub"]: d += f" - {u['sub']}"
        bot.edit_message_text(f"👤 **حسابك:**\n🆔 الآيدي: `{uid}`\n💰 النقط: **{bal_txt}**\n👥 الدعوات: **{u['refs']}**\n🎓 القسم: {d}\n🔢 الكود: `{u['code'] or 'لا يوجد'}`", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=back_btn())
    elif c.data == "invite_friends":
        bot.edit_message_text(f"📢 **شارك البوت مع أصدقائك!**\n\n🔗 رابط الدعوة:\n`https://t.me/{BOT_USERNAME}?start={uid}`\n\n👥 الدعوات: **{u['refs']}**", c.message.chat.id, c.message.message_id, parse_mode="Markdown", reply_markup=back_btn())

@bot.message_handler(func=lambda m: m.from_user.id in user_states)
def login_steps(m):
    uid = m.from_user.id
    if is_banned(uid): return
    u, st = get_user(uid, m.from_user), user_states.get(uid)
    if st == "wait_code":
        u["code"] = m.text; save_db(db); user_states[uid] = "wait_pass"
        bot.send_message(m.chat.id, "🔒 أرسل الآن **كلمة المرور (الباسورد)**:\n*(سيتم حذف الباسورد تلقائياً للأمان)*", parse_mode="Markdown")
    elif st == "wait_pass":
        password_text = m.text
        cost = u.get("cost", 1)
        if u["chances"] < cost and uid != ADMIN_ID: del user_states[uid]; return bot.send_message(m.chat.id, "❌ رصيدك غير كافٍ.")
        if uid != ADMIN_ID: u["chances"] -= cost
        save_db(db)
        bal_txt = "لا نهائي ♾️" if uid == ADMIN_ID else f"{u['chances']} نقطة"
        sec = u["grade"] + (f" ({u['edu']})" if u["edu"] else "") + (f" - {u['sub']}" if u["sub"] else "")
        try: bot.delete_message(m.chat.id, m.message_id)
        except Exception: pass
        del user_states[uid]
        
        platform_url = PLATFORMS["qureo"]
        subject = "py" if "بايثون" in u.get("sub", "") else "js"
        
        status_msg = bot.send_message(
            m.chat.id,
            f"✅ **تم استلام بياناتك وحذف الباسورد!**\n📚 القسم: {sec}\n🔢 كود الطالب: `{u['code']}`\n💰 المتبقي: **{bal_txt}**\n⏳ جاري الدخول إلى المنصة وحل الأسئلة...",
            parse_mode="Markdown",
            reply_markup=back_btn()
        )
        result_text = asyncio.run(solve_platform(u["code"], password_text, platform_url, m.chat.id, status_msg.message_id, subject))
        try:
            bot.edit_message_text(result_text, m.chat.id, status_msg.message_id, parse_mode="Markdown", reply_markup=back_btn())
        except Exception:
            bot.send_message(m.chat.id, result_text, parse_mode="Markdown", reply_markup=back_btn())

print("البوت يعمل الآن بنجاح...")
bot.infinity_polling()
