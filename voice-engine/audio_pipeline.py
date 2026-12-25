import asyncio
import logging

import websockets

from agent import run_agent_turn
from config import settings
from state_machine import CallSession
from stt import stt_engine
from tts import tts_engine

logger = logging.getLogger(__name__)


async def handle_call_stream(websocket):
    """Handle an incoming Asterisk ExternalMedia/AudioSocket WebSocket connection."""
    call_id = websocket.request.headers.get("X-Call-ID", "local-test-call")
    hospital_id = websocket.request.headers.get("X-Hospital-ID", "")
    session = CallSession(call_id=call_id, hospital_id=hospital_id)
    logger.info("Started voice session for call=%s hospital=%s", call_id, hospital_id)

    try:
        async for message in websocket:
            if isinstance(message, str):
                # Text/JSON control or simulated STT input for local testing
                reply = await run_agent_turn(session, message)
                await websocket.send(reply)
            elif isinstance(message, bytes):
                session.handle_barge_in()
                result = await asyncio.to_thread(stt_engine.transcribe_pcm, message)
                text = result["text"]
                if not text:
                    no_input_reply = session.handle_no_input()
                    if no_input_reply:
                        await websocket.send(no_input_reply)
                    continue
                reply = await run_agent_turn(session, text)
                audio_bytes = await asyncio.to_thread(tts_engine.synthesize, reply)
                await websocket.send(audio_bytes if audio_bytes else reply)
    except websockets.ConnectionClosed:
        logger.info("Voice session closed for call=%s", call_id)


async def main():
    logging.basicConfig(level=logging.INFO)
    logger.info(
        "Starting Voice Engine WebSocket server on %s:%s",
        settings.audiosocket_host,
        settings.audiosocket_port,
    )
    async with websockets.serve(handle_call_stream, settings.audiosocket_host, settings.audiosocket_port):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
