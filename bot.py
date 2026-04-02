import discord
from discord.ext import commands
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime
import pytz

TOKEN = "MTQ4OTEwNTEzOTA2MjI3NjM1Nw.GTLeWC.t5wMg7XQNbVJcPUQTF7_Q0qgAfd6Qeob-citUs"
PREFIX = "!"
TIMEZONE = "Asia/Bangkok"

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)
scheduler = AsyncIOScheduler(timezone=pytz.timezone(TIMEZONE))

notify_channels = {}
scheduled_jobs = {}

DAY_MAP = {
    "จันทร์": "0", "mon": "0", "monday": "0",
    "อังคาร": "1", "tue": "1", "tuesday": "1",
    "พุธ": "2", "wed": "2", "wednesday": "2",
    "พฤหัส": "3", "พฤหัสบดี": "3", "thu": "3", "thursday": "3",
    "ศุกร์": "4", "fri": "4", "friday": "4",
    "เสาร์": "5", "sat": "5", "saturday": "5",
    "อาทิตย์": "6", "sun": "6", "sunday": "6",
}

DAY_TH = {
    "0": "จันทร์", "1": "อังคาร", "2": "พุธ",
    "3": "พฤหัสบดี", "4": "ศุกร์", "5": "เสาร์", "6": "อาทิตย์"
}

def parse_days(day_str: str):
    parts = [d.strip().lower() for d in day_str.replace("，", ",").split(",")]
    nums = []
    labels = []
    for p in parts:
        if p in DAY_MAP:
            n = DAY_MAP[p]
            if n not in nums:
                nums.append(n)
                labels.append(DAY_TH[n])
        else:
            return None, None
    return ",".join(sorted(nums)), ", ".join(labels)

@bot.event
async def on_ready():
    print(f"บอท {bot.user} พร้อมใช้งานแล้ว!")
    scheduler.start()

def make_war_message(label="วอร์"):
    embed = discord.Embed(
        title=f"⚔️ แจ้งเตือน {label}!",
        description=f"@everyone ถึงเวลา **{label}** แล้ว! เตรียมตัวด่วน!",
        color=0xFF4444,
        timestamp=datetime.now(pytz.timezone(TIMEZONE))
    )
    embed.set_footer(text="War Reminder Bot")
    return embed

def make_event_message(event_name):
    embed = discord.Embed(
        title=f"📅 กิจกรรม: {event_name}",
        description=f"@everyone ถึงเวลากิจกรรม **{event_name}** แล้ว! รีบมาเลย!",
        color=0x5865F2,
        timestamp=datetime.now(pytz.timezone(TIMEZONE))
    )
    embed.set_footer(text="Event Reminder Bot")
    return embed

async def send_notification(guild_id, embed):
    channel_id = notify_channels.get(guild_id)
    if channel_id:
        channel = bot.get_channel(channel_id)
        if channel:
            await channel.send("@everyone", embed=embed)

@bot.command(name="setchannel")
@commands.has_permissions(administrator=True)
async def set_channel(ctx):
    notify_channels[ctx.guild.id] = ctx.channel.id
    await ctx.send(f"✅ ตั้งห้องแจ้งเตือนเป็น **{ctx.channel.name}** แล้ว!")

@bot.command(name="war")
async def set_war(ctx, time_str: str, days_str: str = "ทุกวัน", *, label: str = "วอร์"):
    """
    !war HH:MM [วัน] [ชื่อ]
    เช่น: !war 20:00
          !war 20:00 จันทร์,พุธ,ศุกร์
          !war 20:00 จันทร์,พุธ Guild War
    """
    try:
        hour, minute = map(int, time_str.split(":"))
    except ValueError:
        await ctx.send("❌ รูปแบบเวลาไม่ถูกต้อง ใช้: `!war HH:MM`")
        return

    guild_id = ctx.guild.id
    job_id = f"war_{guild_id}_{label}"

    if days_str == "ทุกวัน":
        day_of_week = None
        day_label = "ทุกวัน"
    else:
        day_of_week, day_label = parse_days(days_str)
        if day_of_week is None:
            await ctx.send("❌ ชื่อวันไม่ถูกต้อง เช่น `จันทร์,พุธ,ศุกร์`")
            return

    if job_id in scheduled_jobs:
        scheduled_jobs[job_id].remove()

    kwargs = dict(trigger="cron", hour=hour, minute=minute,
                  args=[guild_id, make_war_message(label)], id=job_id)
    if day_of_week:
        kwargs["day_of_week"] = day_of_week

    job = scheduler.add_job(send_notification, **kwargs)
    scheduled_jobs[job_id] = job

    embed = discord.Embed(
        title="⚔️ ตั้งแจ้งเตือนวอร์แล้ว!",
        description=f"จะแจ้งเตือน **{label}** เวลา `{time_str}` ({day_label})",
        color=0xFF4444
    )
    await ctx.send(embed=embed)

@bot.command(name="event")
async def set_event(ctx, time_str: str, days_str: str = "ทุกวัน", *, event_name: str):
    """
    !event HH:MM [วัน] ชื่อกิจกรรม
    เช่น: !event 19:30 Raid Boss
          !event 19:30 เสาร์,อาทิตย์ Raid Boss
    """
    try:
        hour, minute = map(int, time_str.split(":"))
    except ValueError:
        await ctx.send("❌ รูปแบบเวลาไม่ถูกต้อง ใช้: `!event HH:MM ชื่อ`")
        return

    guild_id = ctx.guild.id
    job_id = f"event_{guild_id}_{event_name}"

    if days_str == "ทุกวัน":
        day_of_week = None
        day_label = "ทุกวัน"
    else:
        day_of_week, day_label = parse_days(days_str)
        if day_of_week is None:
            await ctx.send("❌ ชื่อวันไม่ถูกต้อง เช่น `เสาร์,อาทิตย์`")
            return

    if job_id in scheduled_jobs:
        scheduled_jobs[job_id].remove()

    kwargs = dict(trigger="cron", hour=hour, minute=minute,
                  args=[guild_id, make_event_message(event_name)], id=job_id)
    if day_of_week:
        kwargs["day_of_week"] = day_of_week

    job = scheduler.add_job(send_notification, **kwargs)
    scheduled_jobs[job_id] = job

    embed = discord.Embed(
        title="📅 ตั้งแจ้งเตือนกิจกรรมแล้ว!",
        description=f"จะแจ้งเตือน **{event_name}** เวลา `{time_str}` ({day_label})",
        color=0x5865F2
    )
    await ctx.send(embed=embed)

@bot.command(name="once")
async def set_once(ctx, date_str: str, time_str: str, *, label: str = "กิจกรรม"):
    """!once DD/MM HH:MM ชื่อ"""
    try:
        day, month = map(int, date_str.split("/"))
        hour, minute = map(int, time_str.split(":"))
        year = datetime.now().year
        run_time = datetime(year, month, day, hour, minute,
                            tzinfo=pytz.timezone(TIMEZONE))
    except (ValueError, TypeError):
        await ctx.send("❌ รูปแบบไม่ถูกต้อง ใช้: `!once DD/MM HH:MM ชื่อ`")
        return

    if run_time < datetime.now(pytz.timezone(TIMEZONE)):
        await ctx.send("❌ เวลาที่ระบุผ่านมาแล้ว กรุณาระบุเวลาในอนาคต")
        return

    guild_id = ctx.guild.id
    job_id = f"once_{guild_id}_{label}_{date_str}"
    job = scheduler.add_job(
        send_notification, trigger="date", run_date=run_time,
        args=[guild_id, make_event_message(label)], id=job_id
    )
    scheduled_jobs[job_id] = job

    embed = discord.Embed(
        title="🔔 ตั้งแจ้งเตือนครั้งเดียว!",
        description=f"จะแจ้งเตือน **{label}** วันที่ `{date_str}` เวลา `{time_str}`",
        color=0xFFA500
    )
    await ctx.send(embed=embed)

@bot.command(name="list")
async def list_jobs(ctx):
    guild_id = ctx.guild.id
    guild_jobs = {k: v for k, v in scheduled_jobs.items() if str(guild_id) in k}
    if not guild_jobs:
        await ctx.send("📭 ยังไม่มีการแจ้งเตือนในเซิร์ฟเวอร์นี้")
        return
    embed = discord.Embed(title="📋 รายการแจ้งเตือน", color=0x00BFFF)
    for name, job in guild_jobs.items():
        next_run = job.next_run_time
        label = name.split("_", 2)[-1]
        time_str = next_run.strftime("%d/%m %H:%M") if next_run else "ไม่ทราบ"
        embed.add_field(name=f"• {label}", value=f"ครั้งถัดไป: `{time_str}`", inline=False)
    await ctx.send(embed=embed)

@bot.command(name="cancel")
async def cancel_job(ctx, *, name: str):
    guild_id = ctx.guild.id
    found = False
    for job_id in list(scheduled_jobs.keys()):
        if str(guild_id) in job_id and name in job_id:
            scheduled_jobs[job_id].remove()
            del scheduled_jobs[job_id]
            found = True
            break
    if found:
        await ctx.send(f"✅ ยกเลิกการแจ้งเตือน **{name}** แล้ว")
    else:
        await ctx.send(f"❌ ไม่พบการแจ้งเตือนชื่อ **{name}**")

@bot.command(name="testping")
@commands.has_permissions(administrator=True)
async def test_ping(ctx):
    await ctx.send("@everyone", embed=make_war_message("ทดสอบ"))

@bot.command(name="help")
async def show_help(ctx):
    embed = discord.Embed(title="📖 คำสั่งทั้งหมด", color=0x5865F2)
    cmds = [
        ("!setchannel", "ตั้งห้องรับแจ้งเตือน (แอดมิน)"),
        ("!war 20:00", "แจ้งเตือนวอร์ทุกวัน"),
        ("!war 20:00 จันทร์,พุธ,ศุกร์", "แจ้งเตือนวอร์เฉพาะวันที่เลือก"),
        ("!war 20:00 จันทร์,พุธ Guild War", "แจ้งเตือนวอร์พร้อมตั้งชื่อ"),
        ("!event 19:30 Raid Boss", "แจ้งเตือนกิจกรรมทุกวัน"),
        ("!event 19:30 เสาร์,อาทิตย์ Raid Boss", "แจ้งเตือนกิจกรรมเฉพาะวัน"),
        ("!once 05/04 20:00 วอร์พิเศษ", "แจ้งเตือนครั้งเดียว"),
        ("!list", "ดูรายการแจ้งเตือนทั้งหมด"),
        ("!cancel ชื่อ", "ยกเลิกการแจ้งเตือน"),
        ("!testping", "ทดสอบการแจ้งเตือน (แอดมิน)"),
    ]
    for cmd, desc in cmds:
        embed.add_field(name=f"`{cmd}`", value=desc, inline=False)
    await ctx.send(embed=embed)

bot.run(TOKEN)
