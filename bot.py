import os
import logging
from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes
import audio_processor

# Logging setup
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎙️ Welcome to AI Music Studio Bot!\n\n"
        "Send me a voice note and I'll clean it up and make it sound professional.\n\n"
        "Just hit the 🎤 mic button and send your voice recording!"
    )


async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    user = message.from_user

    logger.info(f"Voice note received from {user.first_name} ({user.id})")

    # Let user know we're working on it
    processing_msg = await message.reply_text("🎛️ Processing your audio... please wait!")

    try:
        # 1. Download the voice note from Telegram
        voice_file = await message.voice.get_file()
        input_path = f"/tmp/{user.id}_input.ogg"
        output_path = f"/tmp/{user.id}_output.mp3"

        await voice_file.download_to_drive(input_path)
        logger.info(f"Downloaded voice file for user {user.id}")

        # 2. Process the audio
        success = audio_processor.enhance(input_path, output_path)

        if not success:
            await processing_msg.edit_text("❌ Something went wrong processing your audio. Please try again.")
            return

        # 3. Send the processed audio back
        with open(output_path, "rb") as audio_file:
            await message.reply_audio(
                audio=audio_file,
                title="Enhanced Audio",
                performer="AI Music Studio Bot"
            )

        await processing_msg.edit_text("✅ Done! Here's your enhanced audio 🎧")

    except Exception as e:
        logger.error(f"Error processing voice for user {user.id}: {e}")
        await processing_msg.edit_text("❌ Error processing audio. Please try sending again.")

    finally:
        # Clean up temp files
        for path in [input_path, output_path]:
            if os.path.exists(path):
                os.remove(path)


async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Also handle audio files sent directly (not just voice notes)"""
    message = update.message
    user = message.from_user

    processing_msg = await message.reply_text("🎛️ Processing your audio file... please wait!")

    try:
        audio_file = await message.audio.get_file()
        input_path = f"/tmp/{user.id}_input_audio.mp3"
        output_path = f"/tmp/{user.id}_output_audio.mp3"

        await audio_file.download_to_drive(input_path)

        success = audio_processor.enhance(input_path, output_path)

        if not success:
            await processing_msg.edit_text("❌ Something went wrong. Please try again.")
            return

        with open(output_path, "rb") as af:
            await message.reply_audio(
                audio=af,
                title="Enhanced Audio",
                performer="AI Music Studio Bot"
            )

        await processing_msg.edit_text("✅ Done! Here's your enhanced audio 🎧")

    except Exception as e:
        logger.error(f"Error: {e}")
        await processing_msg.edit_text("❌ Error processing audio. Please try again.")

    finally:
        for path in [input_path, output_path]:
            if os.path.exists(path):
                os.remove(path)


def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN environment variable is not set!")

    app = Application.builder().token(BOT_TOKEN).build()

    # Register handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.VOICE, handle_voice))
    app.add_handler(MessageHandler(filters.AUDIO, handle_audio))

    logger.info("Bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
