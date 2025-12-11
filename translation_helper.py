"""
Translation Helper Module
Sử dụng Google Cloud Translation API để dịch Việt → Anh
"""
import os
from google.cloud import translate_v2 as translate
from functools import lru_cache
import streamlit as st

class TranslationService:
    def __init__(self):
        """
        Khởi tạo Google Cloud Translation API client.
        Cần set GOOGLE_APPLICATION_CREDENTIALS environment variable
        hoặc cung cấp API key.
        """
        self.client = None
        self.enabled = False
        
        try:
            # Thử khởi tạo client
            self.client = translate.Client()
            self.enabled = True
        except Exception as e:
            st.warning(f"Google Cloud Translation API không khả dụng: {e}")
            st.info("💡 Để sử dụng dịch tự động, hãy setup Google Cloud credentials. "
                   "Xem hướng dẫn: https://cloud.google.com/translate/docs/setup")
    
    @lru_cache(maxsize=1000)
    def translate_vi_to_en(self, text: str) -> tuple[str, bool]:
        """
        Dịch văn bản từ tiếng Việt sang tiếng Anh.
        
        Args:
            text: Văn bản cần dịch
            
        Returns:
            tuple: (translated_text, success)
                - translated_text: Văn bản đã dịch (hoặc văn bản gốc nếu lỗi)
                - success: True nếu dịch thành công, False nếu lỗi
        """
        if not text or not text.strip():
            return text, True
        
        if not self.enabled or not self.client:
            return text, False
        
        try:
            # Detect language first
            detection = self.client.detect_language(text)
            detected_lang = detection['language']
            
            # Nếu đã là tiếng Anh, không cần dịch
            if detected_lang == 'en':
                return text, True
            
            # Dịch sang tiếng Anh
            result = self.client.translate(
                text,
                source_language='vi',
                target_language='en'
            )
            
            translated_text = result['translatedText']
            return translated_text, True
            
        except Exception as e:
            st.error(f"Lỗi dịch: {e}")
            return text, False
    
    def batch_translate(self, texts: list[str]) -> list[tuple[str, bool]]:
        """
        Dịch nhiều văn bản cùng lúc.
        
        Args:
            texts: Danh sách văn bản cần dịch
            
        Returns:
            list: Danh sách tuple (translated_text, success)
        """
        return [self.translate_vi_to_en(text) for text in texts]

# Singleton instance
_translation_service = None

def get_translation_service() -> TranslationService:
    """Get or create translation service instance."""
    global _translation_service
    if _translation_service is None:
        _translation_service = TranslationService()
    return _translation_service
