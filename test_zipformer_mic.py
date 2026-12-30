from pathlib import Path
import sherpa_onnx
import sounddevice as sd

model = Path(__file__).parent / "models" / "sherpa-onnx-streaming-zipformer-en-20M-2023-02-17"

recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
    tokens=str(model / "tokens.txt"),
    encoder=str(model / "encoder-epoch-99-avg-1.int8.onnx"),
    decoder=str(model / "decoder-epoch-99-avg-1.onnx"),
    joiner=str(model / "joiner-epoch-99-avg-1.int8.onnx"),
    num_threads=2,
    sample_rate=16000,
    feature_dim=80,
    provider="cpu",
    decoding_method="greedy_search",
    enable_endpoint_detection=True
)

rate = int(sd.query_devices(kind="input")["default_samplerate"])
stream = recognizer.create_stream()
previous = ""

print("Listening... Press Ctrl+C to stop.")

try:
    with sd.InputStream(samplerate=rate, channels=1, dtype="float32") as mic:
        while True:
            samples, overflowed = mic.read(rate // 10)
            if overflowed:
                print("Warning: audio overflow")

            stream.accept_waveform(rate, samples.flatten())

            while recognizer.is_ready(stream):
                recognizer.decode_stream(stream)

            text = recognizer.get_result(stream).strip()

            if text and text != previous:
                print("Partial:", text)
                previous = text

            if recognizer.is_endpoint(stream):
                if text:
                    print("Final:", text)
                recognizer.reset(stream)
                previous = ""

except KeyboardInterrupt:
    print("\nStopped.")