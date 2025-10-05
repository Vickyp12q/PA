import random
import string
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputFile
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ConversationHandler,
    ContextTypes,
    CallbackQueryHandler,
)

# Define conversation states
GMAIL, METHOD = range(2)

# Function to generate random name
def generate_random_name(length=5):
    return ''.join(random.choices(string.ascii_lowercase, k=length))

# Generate Gmail dot variations
def generate_gmail_dot_variations(gmail: str, count: int = 50):
    local, domain = gmail.split('@')
    if domain != 'gmail.com':
        return ["This bot works only with Gmail addresses."]
    variations = set()
    n = len(local)
    for i in range(1, n):
        for j in range(i + 1, n + 1):
            variation = local[:i] + '.' + local[i:j] + '.' + local[j:] + '@' + domain
            variations.add(variation)
            if len(variations) >= count:
                break
        if len(variations) >= count:
            break
    return list(variations)[:count]

# Generate Gmail +randomname variations
def generate_gmail_plus_variations(gmail: str, count: int = 50):
    local, domain = gmail.split('@')
    if domain != 'gmail.com':
        return ["This bot works only with Gmail addresses."]
    variations = set()
    for _ in range(count):
        random_name = generate_random_name()
        variation = f"{local}+{random_name}@{domain}"
        variations.add(variation)
    return list(variations)

# Escape for MarkdownV2
def escape_markdown_v2(text: str) -> str:
    return (
        text.replace('.', '\\.')
        .replace('-', '\\-')
        .replace('+', '\\+')
        .replace('@', '\\@')
        .replace('_', '\\_')
    )

# Start command
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🚀 Send Gmail", callback_data="send_gmail")],
        [InlineKeyboardButton("📜 My Gmail List", callback_data="my_gmails")],
        [InlineKeyboardButton("❌ Cancel", callback_data="cancel")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "👋 Welcome to Gmail Generator Bot!\n\nChoose an option below:",
        reply_markup=reply_markup,
    )

# Handle Send Gmail button
async def send_gmail_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("✉️ Please enter your Gmail address:")
    return GMAIL

# Handle Gmail input
async def handle_gmail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    gmail = update.message.text.strip()
    context.user_data['gmail'] = gmail

    # Save Gmail in user’s personal history
    if 'used_gmails' not in context.user_data:
        context.user_data['used_gmails'] = []
    context.user_data['used_gmails'].append(gmail)

    keyboard = [
        [
            InlineKeyboardButton("Dot Method • .", callback_data="dot"),
            InlineKeyboardButton("Plus Method • +", callback_data="plus"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "Now choose your method 👇",
        reply_markup=reply_markup,
    )
    return METHOD

# Handle method selection
async def handle_method_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    method = query.data
    gmail_address = context.user_data['gmail']

    if method == "dot":
        variations = generate_gmail_dot_variations(gmail_address)
    else:
        variations = generate_gmail_plus_variations(gmail_address)

    if not variations:
        await query.message.reply_text("⚠️ No variations generated.")
    else:
        response = '\n'.join(f"`{escape_markdown_v2(v)}`" for v in variations)
        await query.message.reply_text(response, parse_mode='MarkdownV2')

    return ConversationHandler.END

# Handle My Gmail List button → send as .txt file
async def my_gmail_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    gmails = context.user_data.get('used_gmails', [])
    if not gmails:
        await query.message.reply_text("📭 You haven’t used any Gmail yet.")
        return

    # Create text file with Gmail history
    filename = f"gmail_history_{query.from_user.id}.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write("Your Gmail History:\n\n")
        for g in gmails:
            f.write(f"📧 {g}\n")

    # Send file
    with open(filename, "rb") as f:
        await query.message.reply_document(
            document=InputFile(f, filename),
            caption="📂 Here’s your Gmail history file.",
        )

    # Clean up (optional)
    os.remove(filename)

# Handle Cancel button
async def cancel_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("❌ Cancelled. Type /start to begin again.")
    return ConversationHandler.END

# Cancel command fallback
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Cancelled.")
    return ConversationHandler.END

# Main function
def main():
    token = "7980685628:AAFd4iShXVR5j7f_LhECt55wDBzlXvD_DbM"

    app = ApplicationBuilder().token(token).build()

    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            CallbackQueryHandler(send_gmail_button, pattern="^send_gmail$"),
        ],
        states={
            GMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_gmail)],
            METHOD: [CallbackQueryHandler(handle_method_button, pattern="^(dot|plus)$")],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CallbackQueryHandler(cancel_button, pattern="^cancel$"),
        ],
    )

    # Add handlers
    app.add_handler(conv_handler)
    app.add_handler(CallbackQueryHandler(my_gmail_list, pattern="^my_gmails$"))

    print("🤖 Bot running — Gmail variant generator ready!")
    app.run_polling()

if __name__ == "__main__":
    main()