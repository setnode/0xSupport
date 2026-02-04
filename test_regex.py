
import re

text = "Park Moda PM221 Kadın Bot fiyatı 719,99 TL"
regex = r'[\d.,]+\s*(?:TL|TRY|Lira|₺)'

sanitized = re.sub(regex, 'HIDDEN', text, flags=re.IGNORECASE)
print(f"Original: {text}")
print(f"Sanitized: {sanitized}")

text2 = "Fiyat: 1.299,90TL"
sanitized2 = re.sub(regex, 'HIDDEN', text2, flags=re.IGNORECASE)
print(f"Original: {text2}")
print(f"Sanitized: {sanitized2}")
