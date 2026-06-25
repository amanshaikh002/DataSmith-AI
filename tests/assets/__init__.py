"""
Synthetic test-asset generators.
All assets are created in-memory — no files on disk required.
"""
import io
import struct

# ── PDF ──────────────────────────────────────────────────────────────────────

def create_pdf(text: str) -> bytes:
    """Create a minimal valid PDF containing `text` using PyMuPDF (fitz)."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open()
        page = doc.new_page(width=595, height=842)
        # Wrap long text
        lines = []
        words = text.split()
        line = ""
        for w in words:
            if len(line) + len(w) < 80:
                line += w + " "
            else:
                lines.append(line.strip())
                line = w + " "
        if line:
            lines.append(line.strip())
        y = 72
        for ln in lines:
            page.insert_text((72, y), ln, fontsize=11)
            y += 18
        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()
    except Exception:
        # Raw minimal PDF fallback
        return _raw_pdf(text[:200])


def _raw_pdf(text: str) -> bytes:
    body = (
        "1 0 obj\n<</Type /Catalog /Pages 2 0 R>>\nendobj\n"
        "2 0 obj\n<</Type /Pages /Kids [3 0 R] /Count 1>>\nendobj\n"
        f"3 0 obj\n<</Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]"
        f" /Contents 4 0 R /Resources <</Font <</F1 5 0 R>>>>>>\nendobj\n"
        f"4 0 obj\n<</Length {len(text) + 50}>>\nstream\n"
        f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET\nendstream\nendobj\n"
        "5 0 obj\n<</Type /Font /Subtype /Type1 /BaseFont /Helvetica>>\nendobj\n"
    )
    header = "%PDF-1.4\n"
    xref_pos = len(header) + len(body)
    xref = (
        "xref\n0 6\n"
        "0000000000 65535 f\r\n"
        f"{len(header):010d} 00000 n\r\n"
        "0000000000 00000 f\r\n"
        "0000000000 00000 f\r\n"
        "0000000000 00000 f\r\n"
        "0000000000 00000 f\r\n"
    )
    trailer = f"trailer\n<</Size 6 /Root 1 0 R>>\nstartxref\n{xref_pos}\n%%EOF"
    return (header + body + xref + trailer).encode("latin-1", errors="replace")


# ── IMAGE (PNG) ───────────────────────────────────────────────────────────────

def create_image_with_text(text: str) -> bytes:
    """Create a white PNG with black text drawn on it (PIL required)."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new("RGB", (900, 300), color="white")
        draw = ImageDraw.Draw(img)
        # PIL default font (no TTF needed)
        try:
            font = ImageFont.truetype("arial.ttf", 20)
        except Exception:
            font = ImageFont.load_default()
        # Draw text line-wrapped at 60 chars
        y = 30
        for i in range(0, len(text), 60):
            draw.text((30, y), text[i:i+60], fill="black", font=font)
            y += 35
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        # 1×1 white PNG fallback
        return (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
            b"\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00"
            b"\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18"
            b"\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
        )


# ── WAV (silence) ─────────────────────────────────────────────────────────────

def create_silence_wav(duration_s: float = 2.0, sample_rate: int = 16000) -> bytes:
    """Create a minimal valid WAV file containing silence."""
    num_samples = int(duration_s * sample_rate)
    data = b"\x00\x00" * num_samples  # 16-bit silence
    buf = io.BytesIO()
    buf.write(b"RIFF")
    buf.write(struct.pack("<I", 36 + len(data)))
    buf.write(b"WAVE")
    buf.write(b"fmt ")
    buf.write(struct.pack("<I", 16))          # chunk size
    buf.write(struct.pack("<H", 1))           # PCM
    buf.write(struct.pack("<H", 1))           # mono
    buf.write(struct.pack("<I", sample_rate))
    buf.write(struct.pack("<I", sample_rate * 2))
    buf.write(struct.pack("<H", 2))           # block align
    buf.write(struct.pack("<H", 16))          # bits per sample
    buf.write(b"data")
    buf.write(struct.pack("<I", len(data)))
    buf.write(data)
    return buf.getvalue()


# ── Named content constants ───────────────────────────────────────────────────

INVOICE_TEXT = """
INVOICE #INV-2025-0042
Date: June 25, 2025
Bill To: Vishwakarma Institute of Technology, Pune
From: TechSupply Corp, Mumbai
Description: Cloud Infrastructure Services - Q2 2025
  - 10x Server Instances @ $120/month = $1,200.00
  - 5TB Storage @ $0.023/GB = $115.00
  - Support Package (Premium) = $500.00
Subtotal: $1,815.00
Tax (18% GST): $326.70
TOTAL AMOUNT DUE: $2,141.70
Payment Due: July 25, 2025
Bank: HDFC Bank | Account: 0987654321 | IFSC: HDFC0001234
"""

LONG_ARTICLE = """
Artificial intelligence (AI) is transforming industries across the globe at an unprecedented
pace. From healthcare diagnostics to financial forecasting, AI systems are demonstrating
capabilities that were once thought to be exclusively human. The development of large language
models (LLMs) like GPT-4, Gemini, and Claude has pushed the boundaries of natural language
processing, enabling machines to understand context, generate creative content, and engage in
nuanced reasoning. These models are trained on vast datasets comprising billions of tokens from
diverse sources including books, scientific papers, and web content.

One of the most significant recent advances is the emergence of multimodal AI, which can
process and reason across text, images, audio, and video simultaneously. Companies like Google,
OpenAI, and Anthropic are racing to build systems that can seamlessly integrate information from
multiple modalities. This capability has profound implications for fields like medical imaging,
where an AI might analyze a patient's X-ray while simultaneously reading clinical notes to
provide a comprehensive diagnosis.

The economic impact of AI is projected to be staggering. McKinsey estimates that AI could add
$13 trillion to global economic output by 2030. However, this transformation also raises
important questions about workforce displacement, algorithmic bias, and the concentration of
power in the hands of a few large technology corporations. Policymakers around the world are
grappling with how to regulate AI development while fostering innovation.

Ethical considerations remain central to the AI debate. Issues of privacy, consent, and
accountability are increasingly important as AI systems make decisions that affect people's
lives. The concept of 'AI alignment' — ensuring that AI systems behave in accordance with
human values — has become a major research priority. Organizations like the Machine Intelligence
Research Institute (MIRI) and the Future of Humanity Institute are dedicated to solving these
alignment problems before superintelligent AI becomes a reality.

Despite these challenges, the potential benefits of AI are enormous. In climate science, AI
models are helping researchers understand complex climate patterns and develop more accurate
predictions. In drug discovery, AI is dramatically accelerating the process of identifying
promising therapeutic candidates. In education, personalized AI tutors are showing promise in
improving learning outcomes for students with diverse needs. The coming decade will likely
determine whether humanity is able to harness the power of AI for broad societal benefit.
"""

NEGATIVE_REVIEW = """
I purchased this laptop three months ago and it has been an absolute nightmare from day one.
The battery drains completely within two hours of normal use, despite the manufacturer claiming
8-hour battery life. The keyboard started exhibiting stuck keys after just three weeks, making
typing incredibly frustrating. Customer support was utterly useless — I waited 45 minutes on
hold only to be told to 'reset the device', which obviously did nothing. The screen has
developed a persistent flicker that gives me headaches after 30 minutes of use. To top it off,
the trackpad regularly freezes, forcing me to restart the entire machine several times a day.
This has been the worst technology purchase I have ever made, and I am demanding a full refund.
I would not recommend this product to my worst enemy. Absolutely terrible quality control and
even worse customer service. Save your money and buy literally anything else.
"""

POSITIVE_REVIEW = """
I've been using this productivity app for six months and it has genuinely transformed how I work.
The interface is clean, intuitive, and beautifully designed — I was productive from day one
without any learning curve. The collaboration features are exceptional: real-time syncing works
flawlessly, version history has saved me countless times, and the commenting system makes team
reviews a pleasure rather than a chore. Performance is outstanding even with large documents.
The developers are clearly listening to user feedback — every update brings meaningful
improvements. Customer support responded to my query within two hours and solved my issue
immediately. At this price point, it's genuinely remarkable value. I've recommended it to
everyone on my team and they've all had similarly positive experiences. This is exactly what
good software should look like.
"""

BUGGY_CODE = '''
def find_duplicates(numbers):
    """Find all duplicate numbers in a list."""
    seen = []
    duplicates = []
    for i in range(len(numbers)):
        if numbers[i] in seen:
            duplicates.append(numbers[i])
        else:
            seen.append(numbers[i])
    return duplicates

def binary_search(arr, target):
    """Search for target in sorted array using binary search."""
    left = 0
    right = len(arr)  # BUG: should be len(arr) - 1
    while left < right:
        mid = (left + right) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1  # BUG: should be mid - 1 (this can cause infinite loop)
    return -1

def bubble_sort(arr):
    """Sort array using bubble sort."""
    n = len(arr)
    for i in range(n):
        for j in range(0, n-i-1):  # BUG: inner loop goes to n-i instead of n-i-1
            if arr[j] > arr[j+1]:
                arr[j], arr[j+1] = arr[j+1], arr[j]
    return arr

# Test
print(find_duplicates([1, 2, 3, 2, 4, 3, 5]))
print(binary_search([1, 3, 5, 7, 9], 5))
print(bubble_sort([64, 34, 25, 12, 22, 11, 90]))
'''

PDF_REPORT_1 = """
QUARTERLY FINANCIAL REPORT - Q2 2025
Company: DataStream Analytics Pvt Ltd

Revenue Summary:
Total Revenue: $4.2 million (up 34% year-over-year)
SaaS Subscriptions: $3.1 million (74% of total)
Professional Services: $0.8 million (19% of total)
One-time Licenses: $0.3 million (7% of total)

Key Highlights:
- Customer base grew from 450 to 612 active accounts
- Net Revenue Retention (NRR): 118%
- Monthly Recurring Revenue (MRR): $520,000
- Customer Acquisition Cost (CAC): $2,400
- Average Contract Value (ACV): $14,700

The company achieved profitability for the first time in Q2, reaching EBITDA margin of 8%.
AI-powered features drove 45% of new customer acquisitions this quarter.
"""

PDF_REPORT_2 = """
MARKET RESEARCH ANALYSIS - AI Software Sector Q2 2025

Industry Overview:
The enterprise AI software market reached $18.6 billion globally in Q2 2025,
representing 41% year-over-year growth. Cloud-based AI services dominate at 68% market share.

Competitive Landscape:
- DataStream Analytics gained 2.1% market share in data analytics AI (up from 1.4%)
- Customer sentiment scores for analytics platforms averaged 7.8/10
- Key buying criteria: accuracy (38%), ease of integration (29%), cost (22%), support (11%)

Growth Drivers:
The rapid adoption of AI in financial services, healthcare, and retail is driving
unprecedented demand for analytics platforms. Companies investing in AI show 23% higher
revenue growth compared to non-AI adopters.

Risk Factors:
Regulatory uncertainty around AI in financial services and increasing competition from
hyperscalers (AWS, Azure, GCP) pose challenges for mid-market players.
"""

YOUTUBE_URL = "https://www.youtube.com/watch?v=arj7oStGLkU"
