from app.services.pollinations import verify

if __name__ == "__main__":
    try:
        print(
            "Decoded image",
            verify(
                "One golden reed beside a misty turquoise river, cinematic dawn light, no text"
            ),
        )
    except ValueError as e:
        raise SystemExit(str(e))
    except Exception as e:
        raise SystemExit("Image check failed: " + type(e).__name__)
