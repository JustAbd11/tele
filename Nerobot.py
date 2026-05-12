import asyncio
import json
import os
import random
from datetime import datetime, timedelta
from telethon import TelegramClient, events, Button, utils
from telethon.errors import SessionPasswordNeededError, PhoneCodeInvalidError, UserNotParticipantError
from telethon.tl.functions.channels import GetParticipantRequest


API_ID = 32220564
API_HASH = 'c3048de549dd3c07bb9de40d28db5a04'
BOT_TOKEN = '8649515279:AAFaHKb_YO2RiJSwziTwheYrOWQEZqsF1QA'
OWNER_ID = 8341963162
DEVELOPER_USER = "JustAA2" 

DB_FILE = "bot_database_ultra.json" 

SESSIONS_DIR = "all_sessions"
if not os.path.exists(SESSIONS_DIR):
    os.makedirs(SESSIONS_DIR)


user_clients = {}

def get_client(user_id):
    uid = str(user_id)
    if uid not in user_clients:
       
        session_path = os.path.join(SESSIONS_DIR, f"user_{uid}")
        user_clients[uid] = TelegramClient(session_path, API_ID, API_HASH)
    return user_clients[uid]


def load_db():
    if not os.path.exists(DB_FILE):
        default_data = {
            "subscribers": [OWNER_ID], 
            "settings": {
                "welcome_text": """• أهلاً بك عزيزي 👋🏻 .
• انا بوت اسمي Dark .
• اختصاصي نشر الإعلانات بشكل تلقائي .
• يمكنك نشر إعلاناتك بكل راحة وسلاسة .
————————————————————————
• طريقة الإستخدام:
• - 1 - إربط حسابك .
• - 2 - قم بتعيين المتغيرات .
• - 3 - إبدأ النشر واستمتع بمميزات البوت .""",
                "force_channel": None
            },
            "user_configs": {}
        }
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(default_data, f, indent=4, ensure_ascii=False)
        return default_data
    
    with open(DB_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
        if isinstance(data['subscribers'], list):
            new_subs = {}
            for sub in data['subscribers']:
                new_subs[str(sub)] = "2099-12-31"
            data['subscribers'] = new_subs
        
        if str(OWNER_ID) not in data['subscribers']:
            data['subscribers'][str(OWNER_ID)] = "2099-12-31"
            
        with open(DB_FILE, 'w', encoding='utf-8') as fw:
            json.dump(data, fw, indent=4, ensure_ascii=False)
        return data

def save_db(data):
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def get_user_config(user_id):
    str_id = str(user_id)
    if str_id not in db['user_configs']:
        db['user_configs'][str_id] = {
            "delay": 30,       
            "targets": [],     
            "keywords": {},
            "stats_published": 0,
            "stats_replied": 0,
            "ads": []  
        }
        save_db(db)
    
    if "ads" not in db['user_configs'][str_id]:
        db['user_configs'][str_id]["ads"] = []
        save_db(db)

    if "stats_published" not in db['user_configs'][str_id]:
        db['user_configs'][str_id]["stats_published"] = 0
        db['user_configs'][str_id]["stats_replied"] = 0
        save_db(db)
        
    return db['user_configs'][str_id]

db = load_db()
active_tasks = {} 
state = {
    'step': {},         
    'phone': {},        
    'hash': {},
    'temp_ads': {},
    'temp_sub_id': None,
    'welcome_media': None,
    'temp_keyword': {}
}


bot_client = TelegramClient('loop_bot_session_ultra', API_ID, API_HASH).start(bot_token=BOT_TOKEN)


async def check_subscription(user_id):
    if user_id == OWNER_ID: return True
    subs = db['subscribers']
    return str(user_id) in subs

async def check_force_channel(user_id):
    if user_id == OWNER_ID: return True
    
  
    settings = db.get('settings', {})
    channel = settings.get('uuuxzz')
    if not channel: return True
    
    
    channel_id = "uuuxzz"
    try:
        from telethon.tl.functions.channels import GetParticipantRequest
        from telethon.tl.types import ChannelParticipantMember, ChannelParticipantCreator, ChannelParticipantAdmin
        
        
        participant_info = await bot_client(GetParticipantRequest(channel=channel_id, user_id=user_id))
        p_type = participant_info.participant
        
    
        if isinstance(p_type,
         (ChannelParticipantMember, ChannelParticipantAdmin, ChannelParticipantCreator)):
            	return True
                
        return False
    except:
        
        return False


@bot_client.on(events.NewMessage(pattern='/admin', from_users=OWNER_ID))
async def admin_command(event):
    await show_admin_panel(event)

@bot_client.on(events.NewMessage(pattern='/start'))
async def start_handler(event):
    user_id = event.sender_id
    state['step'][event.sender_id] = None
    if not await check_subscription(user_id):
        await event.respond(f"🚫 **عذراً، يجب تفعيل اشتراكك أولاً.**\nتواصل مع [المطور](https://t.me/{DEVELOPER_USER})", link_preview=False)
        return
    if not await check_force_channel(user_id):
        channel = db.get('settings', {}).get('force_channel', '').replace('@', '')
        msg = "**⚠️ عذراً عزيزي، يجب عليك الاشتراك في قناة البوت أولاً لاستخدام المميزات!**"
        buttons = [
            [Button.url("اضغط هنا للاشتراك 📢", f"https://t.me/{channel}")],
            [Button.inline("✅ تحقق من الاشتراك", data="check_sub_now")] 
        ]
        await event.respond(msg, buttons=buttons)
        return
    await show_user_panel(event)

async def show_admin_panel(event):
    text = f"**👮‍♂️ لوحة الأدمن**"
    buttons = [
        [Button.inline("✅ تفعيل اشتراك", b'admin_add_sub'), Button.inline("❌ إلغاء اشتراك", b'admin_rem_sub')],
        [Button.inline("📋 المشتركين", b'admin_list_subs')],
        [Button.inline("📢 إذاعة للمشتركين", b'admin_broadcast')],
        [Button.inline("📝 رسالة الترحيب", b'admin_set_msg'), Button.inline("🖼 صورة الترحيب", b'admin_set_img')],
        [Button.inline("📢 قناة الإجبار", b'admin_set_ch')],
        [Button.inline("🔙 خروج", b'close_admin')]
    ]
    if isinstance(event, events.CallbackQuery.Event): await event.edit(text, buttons=buttons)
    else: await event.respond(text, buttons=buttons)

async def show_user_panel(event):
    user_id = event.sender_id
    sender = await event.get_sender()
    first_name = sender.first_name if sender.first_name else "الإسم"
    raw_text = db['settings']['welcome_text']
    welcome_text = f"ID : `{user_id}`\nName : {first_name}\n\n" + raw_text
    
    buttons = [
    
    [Button.inline("👤 إدارة الحساب", b'account_menu'), Button.inline("📊 الإحصائيات", b'show_stats')],
    [Button.inline("⏱️ التوقيت", b'set_my_delay')],
    [Button.inline("➕ إضافة قروب", b'add_group'), Button.inline("🗑 حذف قروب", b'del_group')],
    [Button.inline("📢 إدارة الإعلانات", b'ads_menu')],
    [Button.inline("💬 ردود القروبات", b'keywords_menu')],
    [Button.inline("▶️ بدء النشر", b'start_loop'), Button.inline("🛑 إيقاف النشر", b'stop_loop')],
    [Button.url("👨‍💻 المطور", f"https://t.me/{DEVELOPER_USER}")]
        ]	
        
    try:
        media = state.get('welcome_media')
        if isinstance(event, events.CallbackQuery.Event):
            try: await event.edit(welcome_text, buttons=buttons, file=media)
            except: 
                await event.delete()
                await event.respond(welcome_text, buttons=buttons, file=media)
        else: await event.respond(welcome_text, buttons=buttons, file=media)
    except:
        if isinstance(event, events.CallbackQuery.Event): await event.edit(welcome_text, buttons=buttons)
        else: await event.respond(welcome_text, buttons=buttons)

async def show_account_menu(event):
    user_id = event.sender_id
    u_client = get_client(user_id) 
    is_logged_in = False
    
    try:
        
        if u_client:
            if not u_client.is_connected(): 
                await u_client.connect()
            is_logged_in = await u_client.is_user_authorized()
    except: 
        is_logged_in = False
        
    status = "✅ متصل" if is_logged_in else "❌ غير متصل"
    text = f"**👤 إدارة الحساب**\nالحالة: {status}\n\nاختر مما يلي:"
    buttons = [
        [Button.inline("🔗 ربط الحساب", b'login_start')],
        [Button.inline("🔄 تغيير الحساب", b'login_start')],
        [Button.inline("🚪 خروج من الحساب", b'logout_request')],
        [Button.inline("🔙 رجوع", b'user_home')]
    ]
    if isinstance(event, events.CallbackQuery.Event): 
        await event.edit(text, buttons=buttons)

async def show_ads_menu(event):
    user_id = event.sender_id
    cfg = get_user_config(user_id) 
    user_ads = cfg.get('ads', [])
    count = len(user_ads)
    text = f"**📝 إدارة الإعلانات (التدوير التلقائي)**\n\nعدد الإعلانات المحفوظة حالياً: **{count}**\n\nيمكنك إضافة إعلانات جديدة أو حذف إعلان محدد."
    buttons = [
        [Button.inline("➕ إضافة إعلان", b'add_new_ad')],
        [Button.inline("📋 عرض وحذف الإعلانات", b'list_delete_ads')],
        [Button.inline("🗑 حذف الكل", b'clear_ads')],
        [Button.inline("🔙 رجوع", b'user_home')]
    ]
    await event.edit(text, buttons=buttons)

async def show_delete_ads_list(event):
    user_id = event.sender_id
    cfg = get_user_config(user_id)
    user_ads = cfg.get('ads', [])
    if not user_ads:
        await event.answer("⚠️ لا يوجد إعلانات لعرضها.", alert=True)
        return
    text = "**🗑 اختر الإعلان الذي تريد حذفه:**"
    buttons = []
    for i, ad in enumerate(user_ads):
        preview = ad[:15] + "..." 
        btn_text = f"{i+1}. {preview} ❌"
        buttons.append([Button.inline(btn_text, f'del_specific_{i}'.encode())])
    buttons.append([Button.inline("🔙 رجوع", b'ads_menu')])
    await event.edit(text, buttons=buttons)

async def show_stats_menu(event):
    user_id = event.sender_id
    cfg = get_user_config(user_id)
    pub = cfg['stats_published']
    rep = cfg['stats_replied']
    user_ads = len(cfg.get('ads', []))
    targets = len(cfg['targets'])
    text = (
        f"**📊 إحصائياتك الشخصية**\n"
        f"ـــــــــــــــــــــــــــــــــــــــــ\n"
        f"📡 رسائل تم نشرها: **{pub}**\n"
        f"💬 ردود تلقائية: **{rep}**\n"
        f"📝 إعلانات في التدوير: **{user_ads}**\n"
        f"📂 عدد القروبات: **{targets}**\n"
        f"ـــــــــــــــــــــــــــــــــــــــــ\n"
    )
    await event.edit(text, buttons=[[Button.inline("🔙 رجوع", b'user_home')]])

async def show_keywords_menu(event):
    user_id = event.sender_id
    cfg = get_user_config(user_id)
    keywords = cfg['keywords']
    count = len(keywords)
    text = f"**💬 نظام الردود الذكي**\n\nعدد الردود المفعلة: **{count}**"
    buttons = [
        [Button.inline("➕ إضافة رد جديد", b'add_kw')],
        [Button.inline("📋 عرض/حذف الردود", b'list_kw')],
        [Button.inline("🔙 رجوع", b'user_home')]
    ]
    await event.edit(text, buttons=buttons)


@bot_client.on(events.CallbackQuery())
async def callback_handler(event):
    data_decoded = event.data.decode('utf-8')
    user_id = event.sender_id
    
    if user_id not in state['step']: state['step'][user_id] = None

    if data_decoded == 'close_admin': await event.delete()
    elif data_decoded == 'user_home': await show_user_panel(event)
    elif data_decoded == 'account_menu': await show_account_menu(event)
    elif data_decoded == 'keywords_menu': await show_keywords_menu(event)
    elif data_decoded == 'ads_menu': await show_ads_menu(event)
    elif data_decoded == 'show_stats': await show_stats_menu(event)

    elif data_decoded == 'add_new_ad':
        state['step'][user_id] = 'add_ad'
        await event.edit("📝 **أرسل الإعلان (نص) لإضافته للقائمة:**", buttons=[[Button.inline("🔙 إلغاء", b'ads_menu')]])

    elif data_decoded == 'list_delete_ads': await show_delete_ads_list(event)
    elif data_decoded.startswith('del_specific_'):
        try:
            index = int(data_decoded.split('_')[2])
            cfg = get_user_config(user_id)
            if 'ads' in cfg and 0 <= index < len(cfg['ads']):
                cfg['ads'].pop(index)
                save_db(db)
                await event.answer("✅ تم الحذف", alert=True)
                await show_delete_ads_list(event)
            else:
                await event.answer("❌ الإعلان غير موجود", alert=True)
                await show_ads_menu(event)
        except Exception as e: await event.answer(f"خطأ: {e}", alert=True)

    elif data_decoded == 'clear_ads':
        cfg = get_user_config(user_id)
        cfg['ads'] = []
        save_db(db)
        await event.answer("🗑 تم حذف جميع الإعلانات.", alert=True)
        await show_ads_menu(event)

    elif data_decoded == 'login_start':
        state['step'][user_id] = 'phone'
        await event.edit("📱 **أرسل رقم هاتفك مع الدولة:**\nمثال: +96279xxxxx", buttons=[[Button.inline("🔙 إلغاء", b'account_menu')]])

    elif data_decoded == 'logout_request':
        await event.edit("⚠️ **هل أنت متأكد من تسجيل الخروج؟**", buttons=[[Button.inline("✅ نعم", b'logout_confirm')], [Button.inline("🔙 إلغاء", b'account_menu')]])

    elif data_decoded == 'logout_confirm':
        uid = str(user_id)
        u_client = get_client(user_id)
        try:
            if u_client.is_connected():
                await u_client.log_out()
            
            if uid in user_clients:
                del user_clients[uid]
            
            session_path = os.path.join(SESSIONS_DIR, f"user_{uid}.session")
            if os.path.exists(session_path):
                os.remove(session_path)
            
            await event.answer("✅ تم تسجيل الخروج بنجاح!", alert=True)
            await show_account_menu(event)
        except Exception as e:
            if uid in user_clients: del user_clients[uid]
            await event.answer(f"⚠️ تنبيه: {e}", alert=True)
            await show_account_menu(event)
            await show_account_menu(event)
        except Exception as e:
            if uid in user_clients: del user_clients[uid]
        await event.answer(f"⚠️ تنبيه: {e}", alert=True)
        await show_account_menu(event)

    
    elif data_decoded == 'check_sub_now':
        if await check_force_channel(user_id):
            await event.delete() 
            await event.respond("✅ تم التحقق من اشتراكك بنجاح!\n\nأرسل /start الآن لبدء استخدام البوت.")
        else:
            await event.answer("❌ انت غير مشترك بالقناة، اشترك وحاول مرة أخرى.", alert=True)


    elif data_decoded == 'set_my_delay':
        state['step'][user_id] = 'delay'
        await event.edit("⏱ **أرسل وقت الانتظار (بالثواني):**", buttons=[[Button.inline("🔙 إلغاء", b'user_home')]])

    elif data_decoded == 'add_group':
        state['step'][user_id] = 'group_link'
        await event.edit("➕ **أرسل معرف القروب أو الرابط:**\n(يفضل إرسال الرابط للقروبات الخاصة)", buttons=[[Button.inline("🔙 إلغاء", b'user_home')]])

    elif data_decoded == 'del_group':
        state['step'][user_id] = 'del_group_id'
        cfg = get_user_config(user_id)
        if not cfg['targets']:
            await event.answer("⚠️ لا يوجد قروبات.", alert=True)
            return
        
        msg = "🗑 **لحذف قروب، أرسل اليوزر أو الرابط أو اضغط على الإسم:**\n\n"
        u_client = get_client(user_id)
        if not u_client.is_connected(): await u_client.connect()

        for t in cfg['targets']:
            try:
                
                entity = await u_client.get_entity(t)
                link = f"https://t.me/{entity.username}" if entity.username else f"tg://user?id={entity.id}"
                msg += f"🔹 [{entity.title}]({link}) | `{t}`\n"
            except:
                msg += f"🔹 قروب غير معروف | `{t}`\n"
        
        await event.edit(msg, buttons=[[Button.inline("🔙 إلغاء", b'user_home')]], link_preview=False)
        
        count = 0
        async for dialog in u_client.iter_dialogs():
            if dialog.is_group or dialog.is_channel:
                buttons.append([Button.inline(f"➕ {dialog.title}", f"add_f_{dialog.id}".encode())])
                count += 1
                if count >= 20: break 
        
        buttons.append([Button.inline("🔙 رجوع", b'user_home')])
        await event.edit(msg, buttons=buttons)

    elif data_decoded == 'add_kw':
        state['step'][user_id] = 'kw_word'
        await event.edit("1️⃣ **أرسل الكلمة المفتاحية:**\n(مثال: `السعر`)", buttons=[[Button.inline("🔙 إلغاء", b'keywords_menu')]])
    
    elif data_decoded == 'list_kw':
        cfg = get_user_config(user_id)
        kws = cfg['keywords']
        if not kws:
            await event.answer("القائمة فارغة.", alert=True)
            return
        msg = "**📋 قائمة الردود:**\n\n"
        for k, v in kws.items(): msg += f"🔹 **{k}** ⬅️ {v}\n"
        msg += "\n🗑 **لحذف رد، أرسل الكلمة المفتاحية فقط.**"
        state['step'][user_id] = 'del_kw_word'
        await event.edit(msg, buttons=[[Button.inline("🔙 رجوع", b'keywords_menu')]])

    elif data_decoded == 'start_loop':
        cfg = get_user_config(user_id)
        user_ads = cfg.get('ads', [])
        if not user_ads:
            await event.answer("⚠️ قائمة الإعلانات فارغة! أضف إعلانات.", alert=True)
            return
        if not cfg['targets']:
            await event.answer("⚠️ أضف قروبات أولاً!", alert=True)
            return
        if user_id in active_tasks and not active_tasks[user_id].done():
            await event.answer("⚠️ فعال بالفعل!", alert=True)
        else:
            asyncio.create_task(start_user_listener(user_id))
            task = asyncio.create_task(run_user_loop(user_id))
            active_tasks[user_id] = task
            await event.answer("🚀 تم التشغيل بنظام التدوير!", alert=True)

    elif data_decoded == 'stop_loop':
        if user_id in active_tasks:
            active_tasks[user_id].cancel()
            del active_tasks[user_id]
        await event.answer("🛑 تم الإيقاف.", alert=True)

    elif user_id == OWNER_ID:
        if data_decoded == 'admin_add_sub':
            state['step'][user_id] = 'adm_add_sub'
            await event.edit("✅ **أرسل الآيدي للتفعيل:**", buttons=[[Button.inline("🔙 إلغاء", b'adm_home')]])
        elif data_decoded == 'admin_rem_sub':
            state['step'][user_id] = 'adm_rem_sub'
            await event.edit("❌ **أرسل الآيدي للإلغاء:**", buttons=[[Button.inline("🔙 إلغاء", b'adm_home')]])
        elif data_decoded == 'admin_set_msg':
            state['step'][user_id] = 'adm_set_msg'
            await event.edit("📝 **أرسل نص الترحيب:**", buttons=[[Button.inline("🔙 إلغاء", b'adm_home')]])
        elif data_decoded == 'admin_set_img':
            state['step'][user_id] = 'adm_set_img'
            await event.edit("🖼 **أرسل الصورة:**", buttons=[[Button.inline("🔙 إلغاء", b'adm_home')]])
        elif data_decoded == 'admin_set_ch':
            state['step'][user_id] = 'adm_set_ch'
            await event.edit("📢 **أرسل يوزر القناة:**", buttons=[[Button.inline("🔙 إلغاء", b'adm_home')]])
        elif data_decoded == 'admin_broadcast':
            state['step'][user_id] = 'adm_broadcast_msg'
            await event.edit("📢 **أرسل الرسالة (نص أو صورة) لنشرها للمشتركين:**", buttons=[[Button.inline("🔙 إلغاء", b'adm_home')]])
        elif data_decoded == 'adm_home':
            await show_admin_panel(event)
        elif data_decoded == 'admin_list_subs':
            subs = db['subscribers']
            if not subs:
                await event.answer("⚠️ لا يوجد مشتركين.", alert=True)
                return
            await event.answer("⏳ جاري جلب البيانات...", alert=False)
            msg = "**📋 قائمة المشتركين الحالية:**\n\n"
            if isinstance(subs, dict):
                for sub_id, expire_date in subs.items():
                    if str(sub_id) == str(OWNER_ID): continue
                    try:
                        user = await bot_client.get_entity(int(sub_id))
                        name = user.first_name.replace("[", "").replace("]", "")
                        msg += f"👤 [{name}](tg://user?id={sub_id}) | `{sub_id}`\n📅 ينتهي: {expire_date}\n\n"
                    except: msg += f"👤 مستخدم غير معروف | `{sub_id}`\n📅 ينتهي: {expire_date}\n\n"
            await event.edit(msg, buttons=[[Button.inline("🔙 رجوع", b'adm_home')]])


@bot_client.on(events.NewMessage())
async def input_handler(event):
    user_id = event.sender_id
    text = event.message.text
    
    if not text or text.startswith('/'): return
    if user_id not in state['step'] or not state['step'][user_id]: return

    step = state['step'][user_id]

    
    if user_id == OWNER_ID and step.startswith('adm_'):
        if step == 'adm_add_sub':
            try:
                state['temp_sub_id'] = str(text)
                state['step'][user_id] = 'adm_add_sub_days'
                await event.respond(f"📅 الآيدي `{text}` مقبول.\n**الآن أرسل عدد أيام الاشتراك:**")
                return 
            except: 
                await event.respond("❌ أرقام فقط.")
                return

        elif step == 'adm_add_sub_days':
            try:
                days = int(text)
                target_id = state.get('temp_sub_id')
                expiry_date = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
                if isinstance(db['subscribers'], list):
                    db['subscribers'] = {str(uid): "2099-12-31" for uid in db['subscribers']}
                db['subscribers'][str(target_id)] = expiry_date
                save_db(db)
                await event.respond(f"✅ **تم التفعيل!**\nينتهي: {expiry_date}")
                try: await bot_client.send_message(int(target_id), f"✅ **تم تفعيل اشتراكك.**\nالمدة: {days} يوم.")
                except: pass
                state['step'][user_id] = None
                await show_admin_panel(event)
                return
            except ValueError: 
                await event.respond("❌ رقم أيام صحيح فقط.")
                return

        elif step == 'adm_rem_sub':
            try:
                nid = str(text)
                if isinstance(db['subscribers'], dict) and nid in db['subscribers']:
                    del db['subscribers'][nid]
                    save_db(db)
                    await event.respond(f"❌ تم الإلغاء: `{nid}`")
                else: await event.respond("⚠️ غير موجود.")
            except: await event.respond("❌ خطأ.")
            state['step'][user_id] = None
            await show_admin_panel(event)
            return
            
        elif step == 'adm_set_msg':
            db['settings']['welcome_text'] = text
            save_db(db)
            await event.respond("✅ تم التحديث.")
            state['step'][user_id] = None
            await show_admin_panel(event)
            return

        elif step == 'adm_set_img':
            if event.message.media:
                state['welcome_media'] = event.message.media
                await event.respond("✅ تم التحديث.")
            else: await event.respond("⚠️ صورة فقط.")
            state['step'][user_id] = None
            await show_admin_panel(event)
            return

        elif step == 'adm_set_ch':
            db['settings']['force_channel'] = None if text == 'حذف' else ('@' + text if not text.startswith('@') else text)
            save_db(db)
            await event.respond(f"✅ تم التعيين: {text}")
            state['step'][user_id] = None
            await show_admin_panel(event)
            return

        elif step == 'adm_broadcast_msg':
            subs = db['subscribers']
            msg_to_send = event.message
            await event.respond("⏳ **جاري النشر...**")
            success = 0
            blocked = 0
            targets = []
            if isinstance(subs, dict): targets = list(subs.keys())
            else: targets = subs
            for sub_id in targets:
                if str(sub_id) == str(OWNER_ID): continue
                try:
                    await bot_client.send_message(int(sub_id), msg_to_send)
                    success += 1
                except: blocked += 1
                await asyncio.sleep(0.5) 
            await event.respond(f"✅ **تمت الإذاعة بنجاح!**\n\n✅ وصل: {success}\n❌ محظور: {blocked}")
            state['step'][user_id] = None
            await show_admin_panel(event)
            return
        
        return

        
    elif step == 'phone':
        state['phone'][user_id] = text.replace(" ", "")
        try:
            u_client = get_client(user_id)
            if not u_client.is_connected(): await u_client.connect()
            sent = await u_client.send_code_request(state['phone'][user_id])
            state['hash'][user_id] = sent.phone_code_hash
            state['step'][user_id] = 'code'
            await event.respond("🔒 **وصلك كود؟ زد عليه 1 وارسله:**", buttons=[[Button.inline("🔙 إلغاء", b'account_menu')]])
        except Exception as e:
            await event.respond(f"❌ خطأ: {e}")

    elif step == 'code':
        try:
            if not text.isdigit(): return
            u_client = get_client(user_id)
            if not u_client.is_connected(): await u_client.connect()
            real_code = str(int(text) - 1)
            await u_client.sign_in(state['phone'][user_id], real_code, phone_code_hash=state['hash'][user_id])
            state['step'][user_id] = None
            await event.respond("✅ **تم تسجيل الدخول بنجاح!**", buttons=None)
            await asyncio.sleep(1)
            await show_user_panel(event)
        except SessionPasswordNeededError:
            state['step'][user_id] = 'password'
            await event.respond("🔐 **حسابك محمي بكلمة مرور، أرسلها:**")
        except Exception as e:
            await event.respond(f"❌ خطأ: {e}")

    elif step == 'password':
        try:
            u_client = get_client(user_id)
            if not u_client.is_connected(): await u_client.connect()
            await u_client.sign_in(password=text)
            state['step'][user_id] = None
            await event.respond("✅ **تم تسجيل الدخول بنجاح!**", buttons=None)
            await asyncio.sleep(1)
            await show_user_panel(event)
        except Exception as e:
            await event.respond(f"❌ خطأ: {e}")

    elif step == 'password':
        try:
            if not user_client.is_connected(): await user_client.connect()
            await user_client.sign_in(password=text)
            state['step'][user_id] = None
            await event.respond("✅ **تم تسجيل الدخول بنجاح!**", buttons=None)
            await asyncio.sleep(1)
            await show_user_panel(event)
        except Exception as e: await event.respond(f"❌ خطأ: {e}")

    
    elif step == 'add_ad':
        cfg = get_user_config(user_id) 
        if 'ads' not in cfg: cfg['ads'] = []
        
    
        ad_content = text if text else event.message.caption
        if ad_content:
            cfg['ads'].append(ad_content)
            save_db(db)
            state['step'][user_id] = None
            count = len(cfg['ads'])
            await event.respond(f"✅ **تم الحفظ في قاعدتك الخاصة!**\nعدد إعلاناتك: {count}", 
                            buttons=[[Button.inline("📝 إدارة الإعلانات", b'ads_menu')]])
        else:
            await event.respond("⚠️ الإعلان يجب أن يحتوي على نص.")



    elif step == 'delay':
        try:
            delay = int(text)
            db['user_configs'][str(user_id)]['delay'] = delay
            save_db(db)
            state['step'][user_id] = None
            await event.respond(f"✅ **تم التعيين: {delay} ث.**", buttons=[[Button.inline("🏠 القائمة", b'user_home')]])
        except: await event.respond("❌ أرقام فقط.")

    elif step == 'group_link':
        try:
            u_client = get_client(user_id)
            if not u_client.is_connected(): await u_client.connect()
            identifier = int(text) if text.lstrip('-').isdigit() else text
            if not await u_client.is_user_authorized():
                await event.respond("⚠️ اربط الحساب أولاً!")
                return
            entity = await u_client.get_entity(identifier)
            target_id = entity.id
            if hasattr(entity, 'broadcast') or hasattr(entity, 'megagroup'):
                target_id = utils.get_peer_id(entity)
            cfg = get_user_config(user_id)
            if target_id not in cfg['targets']:
                cfg['targets'].append(target_id)
                save_db(db)
                await event.respond(f"✅ **تمت الإضافة:** {entity.title}", buttons=[[Button.inline("➕ إضافة", b'add_group')], [Button.inline("🏠 تم", b'user_home')]])
            else: await event.respond("⚠️ مضاف مسبقاً.")
        except Exception as e: await event.respond(f"❌ خطأ: {e}")

    elif step == 'del_group_id':
        try:
            u_client = get_client(user_id)
            if not u_client.is_connected(): await u_client.connect()
            
            identifier = int(text) if text.lstrip('-').isdigit() else text
            entity = await u_client.get_entity(identifier)
            target_id = entity.id 
            
            cfg = get_user_config(user_id)
            current_targets = [str(t).strip() for t in cfg['targets']]
            tid = str(target_id).strip()
            alt_tid = tid if tid.startswith("-100") else f"-100{tid.lstrip('-')}"
            
            found = False
            for target in current_targets:
                if tid == target or alt_tid == target or target.endswith(tid):
                    cfg['targets'] = [t for t in cfg['targets'] if str(t).strip() != target]
                    found = True
                    break
            
            if found:
                save_db(db)
                await event.respond(f"✅ **تم حذف القروب:** {entity.title}", buttons=[[Button.inline("🏠 تم", b'user_home')]])
            else:
                await event.respond("⚠️ هذا القروب غير موجود في قائمتك.\nجرب إرسال الآيدي الرقمي.")
        except Exception as e:
            await event.respond(f"❌ خطأ: {e}")
        state['step'][user_id] = None

   
    elif step == 'kw_word':

        state['temp_keyword'][user_id] = text
        state['step'][user_id] = 'kw_reply'
        await event.respond(f"2️⃣ **الآن أرسل الرد لكلمة ({text}):**", buttons=[[Button.inline("🔙 إلغاء", b'keywords_menu')]])

    elif step == 'kw_reply':
        word = state['temp_keyword'][user_id]
        reply = text
        cfg = get_user_config(user_id)
        cfg['keywords'][word] = reply
        save_db(db)
        state['step'][user_id] = None
        await event.respond(f"✅ **تمت الإضافة!**", buttons=[[Button.inline("🏠 القائمة", b'keywords_menu')]])

    elif step == 'del_kw_word':
        cfg = get_user_config(user_id)
        if text in cfg['keywords']:
            del cfg['keywords'][text]
            save_db(db)
            await event.respond(f"✅ **تم حذف الرد للكلمة: {text}**", buttons=[[Button.inline("🏠 القائمة", b'keywords_menu')]])
        else:
            await event.respond("⚠️ الكلمة غير موجودة.", buttons=[[Button.inline("🏠 القائمة", b'keywords_menu')]])


replied_messages = []

async def start_user_listener(user_id):
    u_client = get_client(user_id)
    if not u_client.is_connected(): await u_client.connect()
    
    me = await u_client.get_me()
    my_id = me.id

    @u_client.on(events.NewMessage(incoming=True))
    async def group_keyword_listener(event):
        if not event.is_group or not event.is_reply: return 
        
        
        if user_id not in active_tasks or active_tasks[user_id].done(): return

        if event.message.id in replied_messages: return

        try:
            
            cfg = get_user_config(my_id)
            targets = [str(t).strip() for t in cfg.get('targets', [])]
            current_chat = str(event.chat_id).strip()
            
            
            is_target = any(current_chat == t or current_chat.endswith(t) or t.endswith(current_chat) for t in targets)
            
            if not is_target: return 

            reply_message = await event.get_reply_message()
            if not reply_message or reply_message.sender_id != my_id: return
            
            cfg = get_user_config(my_id)
            keywords = cfg.get('keywords', {})
            msg_text = event.raw_text.strip()
            
            for word, reply in keywords.items():
                if word == msg_text or word in msg_text:
                    
                    replied_messages.append(event.message.id)
                    
                    await asyncio.sleep(random.randint(5, 7))
                    await event.reply(reply)
                    
                    db['user_configs'][str(my_id)]['stats_replied'] += 1
                    save_db(db)
                    
                    
                    if len(replied_messages) > 100: replied_messages.pop(0)
                    return 
        except: pass


async def run_user_loop(user_id):
    u_client = get_client(user_id)
    if not u_client.is_connected(): await u_client.connect()
    
    while True:
        cfg = get_user_config(user_id)
        targets = cfg.get('targets', [])
        ads_list = cfg.get('ads', [])
        delay = cfg.get('delay', 250)

        if not targets or not ads_list:
            await bot_client.send_message(user_id, "⚠️ **تنبيه:** النشر متوقف (تأكد من وجود قروبات وإعلانات).")
            break

             
                
        for chat_id in targets:
            try:
                msg_to_send = random.choice(ads_list)
                
                await u_client.send_message(chat_id, msg_to_send)
                
                db['user_configs'][str(user_id)]['stats_published'] += 1
                save_db(db)
                await asyncio.sleep(1.5)


            except Exception as e:
                print(f"Error publishing in {chat_id}: {e}")
                continue


        await asyncio.sleep(delay)


async def check_expired_subs():
    while True:
        try:
            subs = db.get('subscribers', {})
            if isinstance(subs, list):
                await asyncio.sleep(86400)
                continue
            today = datetime.now().date()
            to_remove = []
            for user_id, expiry_str in list(subs.items()):
                if str(user_id) == str(OWNER_ID): continue 
                try:
                    expiry_date = datetime.strptime(expiry_str, "%Y-%m-%d").date()
                    days_left = (expiry_date - today).days
                    if days_left == 1:
                        try: await bot_client.send_message(int(user_id), "⚠️ **تنبيه:** اشتراكك سينتهي غداً!")
                        except: pass 
                    elif days_left < 0:
                        to_remove.append(user_id)
                except: continue 
            if to_remove:
                for uid in to_remove: del db['subscribers'][uid]
                save_db(db)
            await asyncio.sleep(43200) 
        except Exception as e:
            await asyncio.sleep(600)


async def main():
    print("🤖 Bot Online...")
    asyncio.create_task(check_expired_subs())
    await bot_client.run_until_disconnected()

if __name__ == '__main__':
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())