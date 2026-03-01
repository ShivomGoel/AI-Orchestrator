# Slack App Setup Guide

Follow these steps to configure your Slack app:

## Step 1: Create a Slack App

1. Go to [api.slack.com/apps](https://api.slack.com/apps)
2. Click **"Create New App"** → **"From scratch"**
3. Enter:
   - **App Name**: AI Orchestrator (or your preferred name)
   - **Pick a workspace to develop in**: Select your workspace
4. Click **"Create App"**

## Step 2: Add OAuth Scopes

1. In the left sidebar, click **"OAuth & Permissions"**
2. Scroll to **"Scopes"** → **"Bot Token Scopes"**
3. Add these scopes:
   - `chat:write` - Send messages
   - `channels:read` - Read channel list
   - `channels:manage` - Create channels (optional)
   - `groups:read` - Read private channels
   - `im:read` - Read DMs
   - `im:write` - Send DMs

## Step 3: Install App to Workspace

1. Click **"Install to Workspace"** (at the top of OAuth & Permissions page)
2. Click **"Allow"**
3. Copy the **"Bot User OAuth Token"** (starts with `xoxb-`)

## Step 4: Add Signing Secret

1. In left sidebar, click **"Basic Information"**
2. Scroll to **"App Credentials"**
3. Copy the **"Signing Secret"**

## Step 5: Subscribe to Events

1. In left sidebar, click **"Event Subscriptions"**
2. Click **"Enable Events"**
3. Subscribe to these bot events:
   - `message.channels` - Messages in channels
   - `message.groups` - Messages in private channels
   - `message.im` - Messages in DMs
4. Click **"Save Changes"**

## Step 6: Update .env File

Edit your `.env` file:

```env
# Required - Get from OAuth & Permissions page
SLACK_BOT_TOKEN=xoxb-your-bot-token-here

# Required - Get from Basic Information page
SLACK_SIGNING_SECRET=your-signing-secret-here

# Optional - For Socket Mode (not required for this setup)
# SLACK_APP_TOKEN=xapp-your-app-token-here

# Set to true to test without Slack verification
DEBUG=false
```

## Step 7: Run the Server

```bash
python -m shivomos.main
```

## Step 8: Test the Bot

1. Invite the bot to a channel (in Slack, type `/invite @YourBotName`)
2. Try these commands in that channel:

```
/help                    - Show all agents
/dsa status              - Check DSA stats
/dsa explain binary-search - Learn about algorithms
/gym log bench-press    - Log a workout
/gym workout            - Get today's workout
/email draft meeting    - Generate email draft
```

## Troubleshooting

### "channel_not_found" Error
- Make sure the bot is invited to the channel
- Use the channel ID (C...) instead of channel name

### "invalid_auth" Error
- Check your `SLACK_BOT_TOKEN` is correct
- Make sure the token starts with `xoxb-`

### Events not triggering
- Make sure you've subscribed to the events
- Reinstall the app after adding new scopes

### URL Verification Failed
- Make sure your server is publicly accessible (or use ngrok)
- Events require a public URL to verify
