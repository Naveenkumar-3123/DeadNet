# 🤖 Telegram Bot Setup via BotFather

## Step-by-Step Guide

### 1. Open Telegram
Open Telegram on your phone or desktop app.

### 2. Find BotFather
Search for **@BotFather** in Telegram's search bar.
Click on the verified **BotFather** account (it has a blue checkmark).

### 3. Start BotFather
Click **Start** or type `/start` in the chat.

### 4. Create a New Bot
Type: `/newbot`

BotFather will ask two questions:

1. **"What name do you want for your bot?"**
   - Enter a display name, e.g.: `DeadNet Analyzer`

2. **"Choose a username for your bot"**
   - Must end in `bot`, e.g.: `deadnet_analyzer_bot`
   - If taken, try a unique variation

### 5. Copy the Token
BotFather will respond with something like:

```
Done! Congratulations on your new bot. You will find it at t.me/deadnet_analyzer_bot.

Use this token to access the HTTP API:
7123456789:AAH1234abcd5678efgh-XYZwhatever
```

**Copy the token** (the long string starting with numbers).

### 6. Paste into .env
Open your `.env` file in the DeadNet project and replace the placeholder:

```env
TELEGRAM_BOT_TOKEN=7123456789:AAH1234abcd5678efgh-XYZwhatever
```

### 7. Verify
Restart the DeadNet server and your bot is connected!

---

## Optional: Set Description & Commands

In BotFather chat:

| Command | Purpose |
|---------|---------|
| `/setdescription` | Set bot profile description |
| `/setcommands` | Register slash commands for your bot |

### Recommended Commands
```
analyze - Analyze a URL for risk
help - Show usage info
protect - Toggle auto-protection mode
```

Type `/setcommands`, select your bot, then paste the commands above.

---

## Quick Test
After setup, open your bot's link (e.g., `t.me/deadnet_analyzer_bot`) in Telegram and send it a message to verify it's active.
