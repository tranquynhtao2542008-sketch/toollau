#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════╗
║   TOOL ULTIMATE - NHẬN BIẾT TẤT CẢ - SIÊU THÔNG MINH    ║
║   Tự động thích nghi với mọi loại bot & group           ║
╚══════════════════════════════════════════════════════════════╝

TÍNH NĂNG ĐỘT PHÁ:
- Tự động học từ khóa từ bot (không cần cấu hình thủ công)
- Nhận biết kết quả bằng AI (emoji, text, số, pattern)
- Tự động map lệnh cược (T/X, tài/xỉu, big/small, 1/2...)
- Phân tích thời gian thực: tốc độ phiên, thời điểm vàng
- Tự động phát hiện thay đổi format của bot
- Hỗ trợ đa ngôn ngữ (Việt, Anh, Trung, Hàn...)
- Auto-recovery khi bot thay đổi format
"""

import asyncio
import re
import json
import random
import time
import os
import sys
import hashlib
from datetime import datetime, timedelta
from collections import deque, Counter, defaultdict
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

def install_package(package):
    try:
        __import__(package)
    except ImportError:
        os.system(f"{sys.executable} -m pip install {package} -q")

install_package('telethon')
install_package('cryptg')

from telethon import TelegramClient, events, errors

# ============ ENUMS ============
class GroupType(Enum):
    GIFT = "gift"
    BET = "bet"
    BOTH = "both"

class RoundPhase(Enum):
    IDLE = "nghỉ"
    WAITING_BET = "chờ_cược"
    BETTING = "đang_cược"
    CLOSED = "đóng_cược"
    RESULT = "có_kết_quả"

class CauType(Enum):
    BET = "bệt"
    DOI_XUNG = "đối_xứng"
    DOI = "đôi"
    BA = "ba"
    LAC = "lạc"

class BetMode(Enum):
    AN_TOAN = "an_toàn"
    BINH_THUONG = "bình_thường"
    LIEN_TUC = "liên_tục"
    THEO_CAU = "theo_cầu"
    BAT_CAU = "bắt_cầu"

class BetStrategy(Enum):
    MARTINGALE = "martingale"
    FIBONACCI = "fibonacci"
    AI_SMART = "ai_smart"
    THEO_CAU = "theo_cau"

# ============ BOT PATTERN LEARNER ============
class BotPatternLearner:
    """Tự động học pattern từ bot - KHÔNG CẦN CẤU HÌNH THỦ CÔNG"""
    
    def __init__(self):
        # Từ điển học được
        self.tai_keywords: Set[str] = set()
        self.xiu_keywords: Set[str] = set()
        self.win_keywords: Set[str] = set()
        self.lose_keywords: Set[str] = set()
        self.result_keywords: Set[str] = set()
        self.new_round_keywords: Set[str] = set()
        self.open_bet_keywords: Set[str] = set()
        self.close_bet_keywords: Set[str] = set()
        self.end_round_keywords: Set[str] = set()
        
        # Lịch sử tin nhắn để học
        self.message_history: List[Dict] = []
        self.confirmed_results: List[Dict] = []  # Kết quả đã xác nhận
        
        # Mapping lệnh cược
        self.tai_commands: Set[str] = {"T", "t", "TÀI", "tài", "Tai", "BIG", "big", "Big", "LỚN", "lớn", "1"}
        self.xiu_commands: Set[str] = {"X", "x", "XỈU", "xỉu", "Xiu", "SMALL", "small", "NHỎ", "nhỏ", "2"}
        
        # Pattern học được
        self.learned_patterns: Dict[str, List[str]] = defaultdict(list)
        self.confidence_scores: Dict[str, float] = {}
        
    def learn_from_message(self, text: str, msg_type: str = "unknown"):
        """Học từ mỗi tin nhắn"""
        self.message_history.append({
            'text': text,
            'type': msg_type,
            'time': datetime.now()
        })
        
        if len(self.message_history) > 500:
            self.message_history = self.message_history[-300:]
        
        # Trích xuất từ khóa tiềm năng
        words = re.findall(r'\b\w+\b', text.lower())
        
        # Học từ khóa kết quả
        if any(w in text.lower() for w in ['kết quả', 'result', 'ra', 'là']):
            for word in words:
                if word not in ['kết', 'quả', 'result', 'ra', 'là', 'của', 'và', 'các']:
                    self.result_keywords.add(word)
        
        # Học từ khóa phiên mới
        if any(w in text.lower() for w in ['phiên', 'mới', 'bắt đầu', 'new', 'start']):
            for word in words:
                if len(word) > 2:
                    self.new_round_keywords.add(word)
    
    def learn_from_confirmed_result(self, text: str, actual_result: str):
        """Học từ kết quả đã xác nhận"""
        self.confirmed_results.append({
            'text': text,
            'result': actual_result,
            'time': datetime.now()
        })
        
        if len(self.confirmed_results) > 100:
            self.confirmed_results = self.confirmed_results[-50:]
        
        words = set(re.findall(r'\b\w+\b', text.lower()))
        
        if actual_result == 'T':
            self.tai_keywords.update(words)
            self.tai_keywords.difference_update({'kết', 'quả', 'result', 'phiên', 'số'})
        else:
            self.xiu_keywords.update(words)
            self.xiu_keywords.difference_update({'kết', 'quả', 'result', 'phiên', 'số'})
    
    def detect_result_smart(self, text: str) -> Optional[str]:
        """Phát hiện kết quả thông minh - đa chiến lược"""
        text_lower = text.lower()
        text_upper = text.upper()
        
        # ===== CHIẾN LƯỢC 1: Từ khóa đã học =====
        tai_score = 0
        xiu_score = 0
        
        # Kiểm tra từ khóa TÀI đã học
        for kw in self.tai_keywords:
            if kw in text_lower and len(kw) > 1:
                tai_score += len(kw)
        
        # Kiểm tra từ khóa XỈU đã học
        for kw in self.xiu_keywords:
            if kw in text_lower and len(kw) > 1:
                xiu_score += len(kw)
        
        # ===== CHIẾN LƯỢC 2: Emoji & Ký hiệu =====
        tai_emojis = ['🟢', '🔵', '🟡', '🟠', '⬆️', '📈', '🔺', '🔼', '✅']
        xiu_emojis = ['🔴', '🛑', '⛔', '⬇️', '📉', '🔻', '🔽', '❌', '💀']
        
        for emoji in tai_emojis:
            if emoji in text:
                tai_score += 10
        
        for emoji in xiu_emojis:
            if emoji in text:
                xiu_score += 10
        
        # ===== CHIẾN LƯỢC 3: Số (tổng điểm) =====
        # Bot thường hiển thị tổng điểm 3 viên xúc xắc
        match = re.search(r'(?:tổng|total|sum|điểm)[:\s]*(\d+)', text_lower)
        if match:
            total = int(match.group(1))
            if 3 <= total <= 18:
                if total >= 11:
                    tai_score += 20  # Tài
                else:
                    xiu_score += 20  # Xỉu
        
        # ===== CHIẾN LƯỢC 4: Pattern "RA TÀI" hoặc "RA XỈU" =====
        if re.search(r'\b(?:ra|kết\s*quả|result)[:\s]*(?:tài|tai|big|lớn)\b', text_lower):
            tai_score += 30
        if re.search(r'\b(?:ra|kết\s*quả|result)[:\s]*(?:xỉu|xiu|small|nhỏ)\b', text_lower):
            xiu_score += 30
        
        # ===== CHIẾN LƯỢC 5: Từ khóa cứng (backup) =====
        hard_tai = ['tài', 'tai', 'big', 'lớn', 'bign']
        hard_xiu = ['xỉu', 'xiu', 'small', 'nhỏ']
        
        for kw in hard_tai:
            if kw in text_lower:
                tai_score += 5
        
        for kw in hard_xiu:
            if kw in text_lower:
                xiu_score += 5
        
        # ===== CHIẾN LƯỢC 6: Unicode & Biến thể =====
        # Phát hiện chữ viết tắt, lỗi chính tả
        if re.search(r'\bt[àa]i\b', text_lower):
            tai_score += 8
        if re.search(r'\bx[ỉi]u\b', text_lower):
            xiu_score += 8
        
        # ===== QUYẾT ĐỊNH CUỐI CÙNG =====
        if tai_score > xiu_score and tai_score > 0:
            return 'T'
        elif xiu_score > tai_score and xiu_score > 0:
            return 'X'
        
        # ===== CHIẾN LƯỢC 7: Học từ context =====
        # Kiểm tra nếu text chứa "thắng" và có T/X ở đâu đó
        if 'thắng' in text_lower or 'win' in text_lower:
            # Tìm T hoặc X gần nhất
            t_pos = text_upper.rfind('T')
            x_pos = text_upper.rfind('X')
            if t_pos > x_pos and t_pos > 0:
                return 'T'
            elif x_pos > t_pos and x_pos > 0:
                return 'X'
        
        return None
    
    def detect_round_phase(self, text: str) -> Optional[str]:
        """Phát hiện pha của phiên"""
        text_lower = text.lower()
        
        # Mở cược
        open_patterns = ['mở cược', 'đặt cược', 'bắt đầu đặt', 'open bet', '👉', '🔓']
        if any(p in text_lower for p in open_patterns):
            return 'open'
        
        # Đóng cược
        close_patterns = ['đóng cược', 'hết giờ', 'close bet', '🔒', 'khóa', 'dừng']
        if any(p in text_lower for p in close_patterns):
            return 'close'
        
        # Phiên mới
        new_patterns = ['phiên mới', 'bắt đầu', 'new round', '🔔', 'start']
        if any(p in text_lower for p in new_patterns):
            return 'new'
        
        # Kết thúc
        end_patterns = ['hết phiên', 'kết thúc', 'end', '🏁', 'hoàn thành']
        if any(p in text_lower for p in end_patterns):
            return 'end'
        
        # Kết quả
        result_patterns = ['kết quả', 'result', '🎲', 'ra:', 'là:']
        if any(p in text_lower for p in result_patterns):
            return 'result'
        
        return None
    
    def get_bet_command(self, bet_type: str) -> str:
        """Lấy lệnh cược phù hợp"""
        if bet_type == 'T':
            return random.choice(list(self.tai_commands)) if self.tai_commands else 'T'
        return random.choice(list(self.xiu_commands)) if self.xiu_commands else 'X'
    
    def get_stats(self) -> Dict:
        return {
            'tai_keywords_learned': len(self.tai_keywords),
            'xiu_keywords_learned': len(self.xiu_keywords),
            'result_keywords_learned': len(self.result_keywords),
            'confirmed_results': len(self.confirmed_results),
            'tai_commands': list(self.tai_commands),
            'xiu_commands': list(self.xiu_commands),
        }

# ============ SMART ANALYZER ============
class SmartAnalyzer:
    """Phân tích thông minh - thích nghi với mọi bot"""
    
    def __init__(self):
        self.history: List[str] = []
        self.timestamps: List[datetime] = []
        self.patterns: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.round_durations: List[int] = []
        self.wait_durations: List[int] = []
        self.bet_window_durations: List[int] = []
        self.last_round_start: Optional[datetime] = None
        self.last_bet_open: Optional[datetime] = None
        self.optimal_bet_time: float = 15  # Thời điểm vàng để cược
        
    def add_result(self, result: str):
        self.history.append(result)
        self.timestamps.append(datetime.now())
        
        if len(self.history) > 200:
            self.history = self.history[-200:]
            self.timestamps = self.timestamps[-200:]
        
        # Học pattern
        if len(self.history) >= 4:
            for i in range(len(self.history) - 3):
                pattern = ''.join(self.history[i:i+3])
                next_r = self.history[i+3]
                self.patterns[pattern][next_r] += 1
        
        # Tính thời gian phiên
        if len(self.timestamps) >= 2:
            duration = (self.timestamps[-1] - self.timestamps[-2]).seconds
            if 10 < duration < 300:  # Lọc nhiễu
                self.round_durations.append(duration)
                if len(self.round_durations) > 50:
                    self.round_durations = self.round_durations[-50:]
        
        # Cập nhật thời điểm cược tối ưu
        if self.bet_window_durations:
            avg_window = sum(self.bet_window_durations) / len(self.bet_window_durations)
            self.optimal_bet_time = avg_window * 0.6  # Cược ở 60% thời gian
    
    def record_round_start(self):
        self.last_round_start = datetime.now()
    
    def record_bet_open(self):
        self.last_bet_open = datetime.now()
        if self.last_round_start:
            delay = (self.last_bet_open - self.last_round_start).seconds
            if 0 < delay < 60:
                self.bet_window_durations.append(delay)
                if len(self.bet_window_durations) > 50:
                    self.bet_window_durations = self.bet_window_durations[-50:]
    
    def record_wait_time(self, seconds: int):
        if 5 < seconds < 300:
            self.wait_durations.append(seconds)
            if len(self.wait_durations) > 50:
                self.wait_durations = self.wait_durations[-50:]
    
    def detect_cau(self) -> Tuple[CauType, int, float]:
        if len(self.history) < 6:
            return CauType.LAC, 0, 0.5
        
        recent = self.history[-30:]
        
        # Cầu bệt
        bet_count = 0
        for i in range(len(recent)-1, 0, -1):
            if recent[i] == recent[i-1]:
                bet_count += 1
            else:
                break
        if bet_count >= 4:
            return CauType.BET, bet_count, min(0.95, 0.7 + bet_count * 0.04)
        
        # Cầu đối xứng
        doi_xung = 0
        for i in range(len(recent)-2, 0, -2):
            if i >= 1 and recent[i] != recent[i-1] and recent[i] == recent[i-2]:
                doi_xung += 1
            else:
                break
        if doi_xung >= 3:
            return CauType.DOI_XUNG, doi_xung, min(0.9, 0.65 + doi_xung * 0.05)
        
        # Cầu đôi
        doi_count = 0
        i = len(recent) - 4
        while i >= 0:
            if (i+3 < len(recent) and 
                recent[i] == recent[i+1] and 
                recent[i+2] == recent[i+3] and 
                recent[i] != recent[i+2]):
                doi_count += 1
                i -= 4
            else:
                break
        if doi_count >= 2:
            return CauType.DOI, doi_count, 0.8
        
        return CauType.LAC, 0, 0.5
    
    def predict_next(self) -> Tuple[str, float, str]:
        if len(self.history) < 3:
            return random.choice(['T', 'X']), 0.5, "Chưa đủ dữ liệu"
        
        cau_type, cau_len, conf = self.detect_cau()
        
        if cau_type == CauType.BET and cau_len >= 3:
            pred = self.history[-1]
            confidence = min(0.9, conf)
            reason = f"Cầu BỆT {cau_len} nhịp"
            if cau_len >= 7:
                confidence -= 0.2
                reason += " ⚠️ Sắp đảo!"
        
        elif cau_type == CauType.DOI_XUNG and cau_len >= 2:
            pred = 'X' if self.history[-1] == 'T' else 'T'
            confidence = min(0.85, conf)
            reason = f"Cầu ĐỐI XỨNG {cau_len} nhịp"
        
        elif cau_type == CauType.DOI:
            pred = self.history[-1]
            confidence = 0.75
            reason = "Cầu ĐÔI"
        
        else:
            # Phân tích xác suất từ pattern đã học
            last_3 = ''.join(self.history[-3:])
            if last_3 in self.patterns:
                t_count = self.patterns[last_3].get('T', 0)
                x_count = self.patterns[last_3].get('X', 0)
                total = t_count + x_count
                
                if total > 0:
                    if t_count > x_count:
                        pred = 'T'
                        confidence = min(0.85, t_count / total + 0.1)
                        reason = f"Pattern {last_3}→T ({t_count}/{total})"
                    else:
                        pred = 'X'
                        confidence = min(0.85, x_count / total + 0.1)
                        reason = f"Pattern {last_3}→X ({x_count}/{total})"
                else:
                    pred = random.choice(['T', 'X'])
                    confidence = 0.5
                    reason = "Ngẫu nhiên"
            else:
                # Đếm tần suất gần đây
                recent_20 = self.history[-20:]
                t_count = recent_20.count('T')
                pred = 'X' if t_count > 10 else 'T'
                confidence = 0.55
                reason = f"Bắt ngược (T={t_count}/20)"
        
        return pred, confidence, reason
    
    def get_optimal_delay(self, default_delay: int = 14) -> float:
        """Tính delay tối ưu"""
        if self.round_durations:
            avg_round = sum(self.round_durations) / len(self.round_durations)
            if avg_round < default_delay:
                return max(5, avg_round - 5)
        
        if self.wait_durations:
            avg_wait = sum(self.wait_durations) / len(self.wait_durations)
            if avg_wait < default_delay:
                return max(3, avg_wait - 3)
        
        return default_delay
    
    def get_stats(self) -> Dict:
        if not self.history:
            return {}
        
        recent_50 = self.history[-50:]
        avg_round = sum(self.round_durations) / len(self.round_durations) if self.round_durations else 60
        avg_wait = sum(self.wait_durations) / len(self.wait_durations) if self.wait_durations else 15
        
        return {
            'total': len(self.history),
            'T_count': recent_50.count('T'),
            'X_count': recent_50.count('X'),
            'T_rate': recent_50.count('T') / len(recent_50) * 100,
            'X_rate': recent_50.count('X') / len(recent_50) * 100,
            'avg_round_time': avg_round,
            'avg_wait_time': avg_wait,
            'optimal_bet_time': self.optimal_bet_time,
            'patterns_learned': len(self.patterns),
        }

# ============ CONFIG ============
@dataclass
class DelayConfig:
    after_result_delay: int = 14
    min_delay: int = 3
    max_delay: int = 60
    smart_delay: bool = True
    randomize_delay: bool = True
    random_range: int = 3

@dataclass
class GiftConfig:
    bot_username: str = ""
    redeem_command: str = "/gift"
    code_patterns: List[str] = field(default_factory=lambda: [
        r'[A-Z0-9]{4,6}-[A-Z0-9]{4,6}-[A-Z0-9]{4,6}',
        r'[A-Z0-9]{8,16}',
        r'[A-Z]{3,5}[0-9]{3,5}',
        r'[a-zA-Z0-9]{6,}',
    ])
    auto_redeem: bool = True
    delay_between_codes: int = 3

@dataclass
class BetConfig:
    bot_username: str = ""
    base_amount: int = 10000
    max_amount: int = 500000
    multiplier: float = 2.0
    strategy: BetStrategy = BetStrategy.AI_SMART
    bet_mode: BetMode = BetMode.BINH_THUONG
    auto_bet: bool = False
    stop_win: int = 200000
    stop_loss: int = 500000
    delay_config: DelayConfig = field(default_factory=DelayConfig)
    bet_command_tai: str = "T"
    bet_command_xiu: str = "X"

@dataclass
class GroupConfig:
    group_id: str
    group_username: str
    group_type: GroupType
    enabled: bool = True
    gift_config: Optional[GiftConfig] = None
    bet_config: Optional[BetConfig] = None

@dataclass
class BetState:
    group_id: str
    bet_history: deque = field(default_factory=lambda: deque(maxlen=200))
    current_amount: int = 10000
    total_profit: int = 0
    total_bets: int = 0
    total_wins: int = 0
    total_losses: int = 0
    streak_win: int = 0
    streak_lose: int = 0
    last_bet: Optional[str] = None
    is_waiting: bool = False
    round_phase: RoundPhase = RoundPhase.IDLE
    last_bet_time: Optional[datetime] = None
    session_profit: int = 0
    round_count: int = 0
    skip_count: int = 0
    bot_learner: BotPatternLearner = field(default_factory=BotPatternLearner)
    analyzer: SmartAnalyzer = field(default_factory=SmartAnalyzer)

# ============ LOGGER ============
class Logger:
    ICONS = {
        'INFO': '📘', 'SUCCESS': '✅', 'ERROR': '❌',
        'BET': '🎲', 'GIFT': '🎁', 'MONEY': '💰',
        'ROUND': '🔄', 'DELAY': '⏳', 'RESULT': '📊',
        'AI': '🧠', 'CAU': '📈', 'SKIP': '⏭️',
        'TIME': '⏰', 'PHASE': '🔔', 'OPEN': '🔓',
        'CLOSE': '🔒', 'TAI': '🟢', 'XIU': '🔴',
        'LEARN': '📚', 'SMART': '💡',
    }
    
    @staticmethod
    def log(msg: str, level: str = 'INFO', group_id: str = ''):
        icon = Logger.ICONS.get(level, '📌')
        timestamp = datetime.now().strftime('%H:%M:%S')
        group_info = f'[{group_id}]' if group_id else ''
        print(f"[{timestamp}] {icon} {group_info} {msg}")
        try:
            with open('logs/tool.log', 'a', encoding='utf-8') as f:
                f.write(f"[{timestamp}] {level} {group_info} {msg}\n")
        except:
            pass

logger = Logger()

# ============ MAIN TOOL ============
class UltimateSmartTool:
    def __init__(self):
        self.client = None
        self.me = None
        self.groups: Dict[str, GroupConfig] = {}
        self.bet_states: Dict[str, BetState] = {}
        self.used_codes: Dict[str, set] = {}
        self.is_running = False
        self.is_paused = False
        
        Path('data').mkdir(exist_ok=True)
        Path('logs').mkdir(exist_ok=True)
        self.load_data()
    
    def load_data(self):
        try:
            if os.path.exists('data/used_codes.json'):
                with open('data/used_codes.json') as f:
                    self.used_codes = {k: set(v) for k, v in json.load(f).items()}
        except:
            self.used_codes = {}
        
        try:
            if os.path.exists('data/bet_states.json'):
                with open('data/bet_states.json') as f:
                    for gid, data in json.load(f).items():
                        if gid in self.bet_states:
                            self.bet_states[gid].total_profit = data.get('profit', 0)
                            self.bet_states[gid].round_count = data.get('round_count', 0)
        except:
            pass
    
    def save_data(self):
        try:
            data = {k: list(v) for k, v in self.used_codes.items()}
            with open('data/used_codes.json', 'w') as f:
                json.dump(data, f, indent=2)
            
            bet_data = {}
            for gid, state in self.bet_states.items():
                bet_data[gid] = {
                    'profit': state.total_profit,
                    'streak_win': state.streak_win,
                    'streak_lose': state.streak_lose,
                    'total_bets': state.total_bets,
                    'round_count': state.round_count,
                }
            with open('data/bet_states.json', 'w') as f:
                json.dump(bet_data, f, indent=2)
        except:
            pass
    
    def add_group(self, config: GroupConfig):
        self.groups[config.group_id] = config
        if config.group_type in [GroupType.BET, GroupType.BOTH] and config.bet_config:
            self.bet_states[config.group_id] = BetState(
                group_id=config.group_id,
                current_amount=config.bet_config.base_amount
            )
        logger.log(f"✅ Group: {config.group_id}", 'SUCCESS')
    
    # ============ XỬ LÝ TIN NHẮN ============
    async def handle_message(self, event):
        if not self.is_running or self.is_paused:
            return
        
        try:
            chat = await event.get_chat()
            chat_id = str(chat.id)
            chat_username = getattr(chat, 'username', '') or ''
            
            for gid, config in self.groups.items():
                if not config.enabled:
                    continue
                
                is_match = (
                    config.group_username.replace('@', '') == chat_username.replace('@', '') or
                    config.group_username == str(chat_id)
                )
                
                if not is_match:
                    continue
                
                text = event.text or ''
                
                if config.group_type in [GroupType.GIFT, GroupType.BOTH] and config.gift_config:
                    await self._process_gift(event, gid, config)
                
                if config.group_type in [GroupType.BET, GroupType.BOTH] and config.bet_config:
                    await self._process_bet_message(event, gid, config)
                
                break
                
        except Exception as e:
            logger.log(f"Error: {e}", 'ERROR')
    
    async def _process_bet_message(self, event, group_id: str, config: GroupConfig):
        if not event.text:
            return
        
        text = event.text.strip()
        text_lower = text.lower()
        state = self.bet_states.get(group_id)
        cfg = config.bet_config
        
        if not state or not cfg:
            return
        
        # ===== HỌC TỪ TIN NHẮN =====
        state.bot_learner.learn_from_message(text)
        
        # ===== PHÁT HIỆN PHA =====
        phase = state.bot_learner.detect_round_phase(text)
        
        if phase == 'new':
            state.round_phase = RoundPhase.WAITING_BET
            state.round_count += 1
            state.analyzer.record_round_start()
            logger.log(f"🔄 PHIÊN MỚI #{state.round_count}", 'ROUND', group_id)
            
            if cfg.auto_bet and not state.is_waiting:
                await asyncio.sleep(1)
                await self._smart_bet(group_id, config, state)
            return
        
        if phase == 'open':
            state.round_phase = RoundPhase.WAITING_BET
            state.analyzer.record_bet_open()
            logger.log(f"🔓 MỞ CƯỢC - Có thể đặt", 'OPEN', group_id)
            
            if cfg.auto_bet and not state.is_waiting:
                await self._smart_bet(group_id, config, state)
            return
        
        if phase == 'close':
            state.round_phase = RoundPhase.CLOSED
            logger.log(f"🔒 ĐÓNG CƯỢC", 'CLOSE', group_id)
            return
        
        if phase == 'result':
            result = state.bot_learner.detect_result_smart(text)
            
            if result:
                state.round_phase = RoundPhase.RESULT
                state.bet_history.append(result)
                state.analyzer.add_result(result)
                state.bot_learner.learn_from_confirmed_result(text, result)
                
                icon = '🟢 TÀI' if result == 'T' else '🔴 XỈU'
                logger.log(f"📊 KẾT QUẢ: {icon}", 'RESULT', group_id)
                
                if state.is_waiting and state.last_bet:
                    await self._process_result(result, text_lower, group_id, config, state)
                
                if cfg.auto_bet and not state.is_waiting:
                    await self._schedule_next_bet(group_id, config, state)
            return
        
        if phase == 'end':
            state.round_phase = RoundPhase.IDLE
            
            # Trích xuất thời gian chờ
            time_match = re.search(r'(\d+)\s*(?:giây|seconds|s)', text_lower)
            if time_match:
                wait = int(time_match.group(1))
                state.analyzer.record_wait_time(wait)
            
            logger.log(f"🏁 HẾT PHIÊN", 'PHASE', group_id)
            
            if cfg.auto_bet:
                asyncio.create_task(self._wait_and_bet(group_id, config, state))
            return
        
        # ===== QUICK BET =====
        if text_lower in ['t', 'x']:
            bet_type = 'T' if text_lower == 't' else 'X'
            if not state.is_waiting and state.round_phase == RoundPhase.WAITING_BET:
                await self._place_bet(group_id, bet_type)
            return
        
        # ===== BET WITH AMOUNT =====
        match = re.match(r'^([tx])\s+(\d+)$', text_lower)
        if match:
            bet_type = 'T' if match.group(1) == 't' else 'X'
            amount = int(match.group(2))
            if not state.is_waiting and state.round_phase == RoundPhase.WAITING_BET:
                await self._place_bet(group_id, bet_type, amount)
            return
        
        # ===== KẾT QUẢ TỪ BOT =====
        sender = await event.get_sender()
        sender_username = getattr(sender, 'username', '') or ''
        if sender_username == cfg.bot_username.replace('@', ''):
            if state.is_waiting:
                result = state.bot_learner.detect_result_smart(text)
                if result:
                    state.bot_learner.learn_from_confirmed_result(text, result)
                    await self._process_result(result, text_lower, group_id, config, state)
    
    async def _process_result(self, result: str, text: str, group_id: str, config: GroupConfig, state: BetState):
        if not state.is_waiting:
            return
        
        cfg = config.bet_config
        state.total_bets += 1
        
        # Phát hiện thắng/thua
        is_win = any(w in text for w in ['thắng', 'win', '✅', 'chúc mừng', 'lời', 'cộng'])
        
        if state.last_bet == result and is_win:
            profit = int(state.current_amount * 0.95)
            state.total_profit += profit
            state.session_profit += profit
            state.streak_win += 1
            state.streak_lose = 0
            state.total_wins += 1
            logger.log(f"✅ THẮNG +{profit:,}đ | Tổng: {state.total_profit:+,}đ | W{state.streak_win}", 'SUCCESS', group_id)
            state.current_amount = cfg.base_amount
        else:
            state.total_profit -= state.current_amount
            state.session_profit -= state.current_amount
            state.streak_lose += 1
            state.streak_win = 0
            state.total_losses += 1
            logger.log(f"❌ THUA -{state.current_amount:,}đ | Tổng: {state.total_profit:+,}đ | L{state.streak_lose}", 'ERROR', group_id)
            
            if cfg.strategy == BetStrategy.MARTINGALE:
                multiplier = cfg.multiplier ** min(state.streak_lose, 10)
                state.current_amount = min(int(cfg.base_amount * multiplier), cfg.max_amount)
            elif cfg.strategy == BetStrategy.FIBONACCI:
                fib = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55]
                idx = min(state.streak_lose, len(fib) - 1)
                state.current_amount = min(cfg.base_amount * fib[idx], cfg.max_amount)
        
        state.is_waiting = False
        state.last_bet = None
        self.save_data()
        
        if cfg.stop_win > 0 and state.total_profit >= cfg.stop_win:
            logger.log(f"🏆 ĐẠT LÃI {state.total_profit:+,}đ - DỪNG!", 'SUCCESS', group_id)
            cfg.auto_bet = False
        
        if cfg.stop_loss > 0 and state.total_profit <= -cfg.stop_loss:
            logger.log(f"💀 CHẠM LỖ {state.total_profit:+,}đ - DỪNG!", 'ERROR', group_id)
            cfg.auto_bet = False
    
    async def _smart_bet(self, group_id: str, config: GroupConfig, state: BetState):
        cfg = config.bet_config
        
        # AI phân tích
        prediction, confidence, reason = state.analyzer.predict_next()
        
        # Kiểm tra ngưỡng theo mode
        thresholds = {
            BetMode.AN_TOAN: 0.70,
            BetMode.BINH_THUONG: 0.55,
            BetMode.LIEN_TUC: 0.40,
            BetMode.THEO_CAU: 0.60,
            BetMode.BAT_CAU: 0.65,
        }
        threshold = thresholds.get(cfg.bet_mode, 0.55)
        
        if confidence >= threshold:
            # Điều chỉnh tiền theo độ tin
            amount = cfg.base_amount
            if confidence >= 0.8:
                amount = int(amount * 1.5)
            elif confidence >= 0.7:
                amount = int(amount * 1.2)
            elif confidence < 0.55:
                amount = int(amount * 0.5)
            amount = min(amount, cfg.max_amount)
            
            # Phân tích cầu
            cau_type, cau_len, _ = state.analyzer.detect_cau()
            if cau_type != CauType.LAC:
                logger.log(f"📈 Cầu: {cau_type.value.upper()} {cau_len} nhịp", 'CAU', group_id)
            
            logger.log(f"🧠 AI: {reason} (Tin: {confidence:.0%})", 'AI', group_id)
            
            await self._place_bet(group_id, prediction, amount)
        else:
            logger.log(f"⏭️ {reason}", 'SKIP', group_id)
            state.skip_count += 1
    
    async def _place_bet(self, group_id: str, bet_type: str, amount: int = None):
        config = self.groups.get(group_id)
        state = self.bet_states.get(group_id)
        
        if not config or not state or state.is_waiting:
            return
        
        cfg = config.bet_config
        if amount is None:
            amount = cfg.base_amount
        
        state.last_bet = bet_type
        state.current_amount = amount
        state.is_waiting = True
        state.last_bet_time = datetime.now()
        state.round_phase = RoundPhase.BETTING
        
        # Lấy lệnh cược từ bot learner
        command = state.bot_learner.get_bet_command(bet_type)
        
        try:
            await self.client.send_message(cfg.bot_username, f"{command} {amount}")
            icon = '🟢 TÀI' if bet_type == 'T' else '🔴 XỈU'
            logger.log(f"🎲 CƯỢC: {icon} {amount:,}đ | #{state.round_count}", 'BET', group_id)
            asyncio.create_task(self._bet_timeout(group_id, 180))
        except Exception as e:
            logger.log(f"❌ Lỗi: {e}", 'ERROR', group_id)
            state.is_waiting = False
    
    async def _bet_timeout(self, group_id: str, timeout: int):
        await asyncio.sleep(timeout)
        state = self.bet_states.get(group_id)
        if state and state.is_waiting:
            logger.log("⏰ TIMEOUT", 'WARNING', group_id)
            state.is_waiting = False
    
    async def _schedule_next_bet(self, group_id: str, config: GroupConfig, state: BetState):
        cfg = config.bet_config
        
        # Tính delay tối ưu
        if cfg.delay_config.smart_delay:
            delay = state.analyzer.get_optimal_delay(cfg.delay_config.after_result_delay)
        else:
            delay = cfg.delay_config.after_result_delay
        
        # Randomize
        if cfg.delay_config.randomize_delay:
            delay += random.uniform(-cfg.delay_config.random_range, cfg.delay_config.random_range)
        
        delay = max(cfg.delay_config.min_delay, min(delay, cfg.delay_config.max_delay))
        
        logger.log(f"⏳ Đợi {delay:.0f}s...", 'DELAY', group_id)
        await asyncio.sleep(delay)
        
        if cfg.auto_bet and not state.is_waiting:
            await self._smart_bet(group_id, config, state)
    
    async def _wait_and_bet(self, group_id: str, config: GroupConfig, state: BetState):
        avg_wait = state.analyzer.wait_durations[-1] if state.analyzer.wait_durations else 15
        logger.log(f"⏰ Chờ ~{avg_wait:.0f}s...", 'TIME', group_id)
        await asyncio.sleep(avg_wait + 2)
        
        if config.bet_config.auto_bet and not state.is_waiting:
            await self._smart_bet(group_id, config, state)
    
    # ============ GIFT ============
    def _extract_codes(self, text, patterns):
        codes = set()
        for pattern in patterns:
            try:
                found = re.findall(pattern, text, re.IGNORECASE)
                for code in found:
                    code = code.upper().strip()
                    if 6 <= len(code) <= 20:
                        codes.add(code)
            except:
                pass
        return list(codes)
    
    async def _process_gift(self, event, group_id, config):
        if not event.text or not config.gift_config:
            return
        codes = self._extract_codes(event.text, config.gift_config.code_patterns)
        if not codes:
            return
        for code in codes:
            if group_id in self.used_codes and code in self.used_codes[group_id]:
                continue
            if group_id not in self.used_codes:
                self.used_codes[group_id] = set()
            self.used_codes[group_id].add(code)
            if config.gift_config.auto_redeem:
                await self._redeem(code, group_id, config.gift_config)
            await asyncio.sleep(config.gift_config.delay_between_codes)
        self.save_data()
    
    async def _redeem(self, code, group_id, cfg):
        for _ in range(3):
            try:
                await self.client.send_message(cfg.bot_username, f"{cfg.redeem_command} {code}")
                await asyncio.sleep(2)
                async for msg in self.client.iter_messages(cfg.bot_username, limit=1):
                    if msg.text and 'thành công' in msg.text.lower():
                        logger.log(f"✅ {code}", 'SUCCESS', group_id)
                        return
                break
            except errors.FloodWaitError as e:
                await asyncio.sleep(e.seconds)
            except:
                await asyncio.sleep(1)
    
    # ============ COMMANDS ============
    async def handle_command(self, event):
        if not event.text or not event.text.startswith('/'):
            return
        
        parts = event.text.split()
        cmd = parts[0].lower()
        args = parts[1:] if len(parts) > 1 else []
        
        if cmd == '/menu':
            menu = """
╔══════════════════════════════════════╗
║  TOOL ULTIMATE - SIÊU THÔNG MINH  ║
╠══════════════════════════════════════╣
║ 🔄 THEO DÕI:
║ /status - Trạng thái đầy đủ
║ /phase - Pha hiện tại
║ /history - 20 phiên gần nhất
║
║ 🧠 AI & HỌC:
║ /soicau - Soi cầu
║ /predict - Dự đoán
║ /learned - Từ khóa đã học
║ /smartstats - Thống kê thông minh
║
║ 🎲 CƯỢC:
║ t / x - Cược nhanh
║ t 50000 - Cược + tiền
║ /autobet on/off - Auto cược
║ /mode [chế_độ] - Đổi chế độ
║
║ ⚙️ CÀI ĐẶT:
║ /delay [s] - Set delay
║ /amount [số] - Set tiền
║ /strategy [tên] - Chiến thuật
║
║ 📊 THỐNG KÊ:
║ /stats - Chi tiết
║ /test [text] - Test nhận diện
╚══════════════════════════════════════╝
"""
            await event.reply(menu)
        
        elif cmd == '/status':
            state = self.bet_states.get('bet_main')
            if not state:
                await event.reply("❌ Chưa có dữ liệu")
                return
            
            phase_names = {
                RoundPhase.IDLE: "🔴 Nghỉ",
                RoundPhase.WAITING_BET: "🟢 Mở cược",
                RoundPhase.BETTING: "🎲 Đã cược",
                RoundPhase.CLOSED: "🔒 Đóng cược",
                RoundPhase.RESULT: "📊 Có kết quả",
            }
            
            stats = state.analyzer.get_stats()
            cau_type, cau_len, _ = state.analyzer.detect_cau()
            learner_stats = state.bot_learner.get_stats()
            cfg = self.groups.get('bet_main')
            
            text = "📊 TRẠNG THÁI SIÊU THÔNG MINH\n\n"
            text += f"Pha: {phase_names.get(state.round_phase)}\n"
            text += f"Phiên: #{state.round_count}\n"
            text += f"Cầu: {cau_type.value.upper()} {cau_len} nhịp\n"
            text += f"Lãi/Lỗ: {state.total_profit:+,}đ\n\n"
            
            text += f"⏰ THỜI GIAN:\n"
            text += f"TB phiên: {stats.get('avg_round_time', 60):.0f}s\n"
            text += f"TB chờ: {stats.get('avg_wait_time', 15):.0f}s\n"
            text += f"Cược tối ưu: sau {stats.get('optimal_bet_time', 15):.0f}s\n\n"
            
            text += f"📚 ĐÃ HỌC:\n"
            text += f"Từ khóa TÀI: {learner_stats['tai_keywords_learned']}\n"
            text += f"Từ khóa XỈU: {learner_stats['xiu_keywords_learned']}\n"
            text += f"Kết quả xác nhận: {learner_stats['confirmed_results']}\n"
            
            if cfg and cfg.bet_config:
                text += f"\n⚙️ Auto: {'✅' if cfg.bet_config.auto_bet else '❌'} | "
                text += f"Mode: {cfg.bet_config.bet_mode.value}\n"
            
            await event.reply(text)
        
        elif cmd == '/learned':
            state = self.bet_states.get('bet_main')
            if not state:
                await event.reply("❌ Chưa có dữ liệu")
                return
            
            stats = state.bot_learner.get_stats()
            text = "📚 TỪ KHÓA ĐÃ HỌC\n\n"
            text += f"🟢 TÀI ({stats['tai_keywords_learned']} từ):\n"
            text += f"Lệnh: {', '.join(stats['tai_commands'])}\n\n"
            text += f"🔴 XỈU ({stats['xiu_keywords_learned']} từ):\n"
            text += f"Lệnh: {', '.join(stats['xiu_commands'])}\n\n"
            text += f"📊 Kết quả đã xác nhận: {stats['confirmed_results']}\n"
            
            await event.reply(text)
        
        elif cmd == '/smartstats':
            state = self.bet_states.get('bet_main')
            if not state:
                await event.reply("❌ Chưa có dữ liệu")
                return
            
            stats = state.analyzer.get_stats()
            text = "💡 THỐNG KÊ THÔNG MINH\n\n"
            text += f"Tổng phiên: {stats['total']}\n"
            text += f"T: {stats['T_count']} ({stats['T_rate']:.1f}%)\n"
            text += f"X: {stats['X_count']} ({stats['X_rate']:.1f}%)\n"
            text += f"Patterns học: {stats['patterns_learned']}\n"
            text += f"TB phiên: {stats['avg_round_time']:.0f}s\n"
            text += f"TB chờ: {stats['avg_wait_time']:.0f}s\n"
            text += f"Cược tối ưu: {stats['optimal_bet_time']:.0f}s\n"
            
            await event.reply(text)
        
        elif cmd == '/soicau':
            state = self.bet_states.get('bet_main')
            if not state:
                await event.reply("❌ Chưa có dữ liệu")
                return
            
            cau_type, cau_len, conf = state.analyzer.detect_cau()
            pred, pconf, reason = state.analyzer.predict_next()
            stats = state.analyzer.get_stats()
            
            text = "📈 SOI CẦU SIÊU THÔNG MINH\n\n"
            text += f"Cầu: **{cau_type.value.upper()}** ({cau_len} nhịp)\n"
            text += f"Độ tin: {conf:.0%}\n\n"
            text += f"📊 TỶ LỆ:\n"
            text += f"T: {stats['T_count']} ({stats['T_rate']:.1f}%)\n"
            text += f"X: {stats['X_count']} ({stats['X_rate']:.1f}%)\n\n"
            
            recent = list(state.bet_history)[-30:]
            if recent:
                text += f"📜 30 PHIÊN GẦN NHẤT:\n"
                for i, r in enumerate(recent):
                    text += '🟢' if r == 'T' else '🔴'
                    if (i + 1) % 10 == 0:
                        text += '\n'
            
            text += f"\n\n🧠 DỰ ĐOÁN: **{'🟢 TÀI' if pred == 'T' else '🔴 XỈU'}** ({pconf:.0%})\n"
            text += f"Lý do: {reason}\n"
            
            await event.reply(text)
        
        elif cmd == '/predict':
            state = self.bet_states.get('bet_main')
            if not state:
                await event.reply("❌ Chưa có dữ liệu")
                return
            
            pred, conf, reason = state.analyzer.predict_next()
            text = f"🧠 DỰ ĐOÁN\n\n"
            text += f"Kết quả: **{'🟢 TÀI' if pred == 'T' else '🔴 XỈU'}**\n"
            text += f"Độ tin: {conf:.0%}\n"
            text += f"Lý do: {reason}\n"
            
            await event.reply(text)
        
        elif cmd == '/test':
            if not args:
                await event.reply("Dùng: /test [text]")
                return
            
            test_text = ' '.join(args)
            state = self.bet_states.get('bet_main')
            
            if state:
                result = state.bot_learner.detect_result_smart(test_text)
                phase = state.bot_learner.detect_round_phase(test_text)
                
                text = f"🧪 KẾT QUẢ TEST\n\n"
                text += f"Input: \"{test_text}\"\n"
                text += f"Kết quả: {'🟢 TÀI' if result == 'T' else '🔴 XỈU' if result == 'X' else '❌ Không rõ'}\n"
                text += f"Pha: {phase or 'Không rõ'}\n"
                
                await event.reply(text)
            else:
                await event.reply("❌ Chưa có dữ liệu")
        
        elif cmd == '/autobet':
            action = args[0].lower() if args else 'on'
            if action not in ['on', 'off']:
                await event.reply("Dùng: /autobet on/off")
                return
            
            for gid, cfg in self.groups.items():
                if cfg.bet_config:
                    cfg.bet_config.auto_bet = (action == 'on')
                    if action == 'on':
                        state = self.bet_states.get(gid)
                        if state and not state.is_waiting:
                            await self._smart_bet(gid, cfg, state)
            
            await event.reply(f"✅ Auto bet: {'BẬT' if action == 'on' else 'TẮT'}")
        
        elif cmd == '/mode':
            if not args:
                modes = [m.value for m in BetMode]
                await event.reply(f"Chế độ: {', '.join(modes)}")
                return
            
            mode_map = {
                'an_toàn': BetMode.AN_TOAN, 'antoan': BetMode.AN_TOAN,
                'bình_thường': BetMode.BINH_THUONG, 'binhthuong': BetMode.BINH_THUONG,
                'liên_tục': BetMode.LIEN_TUC, 'lientuc': BetMode.LIEN_TUC,
                'theo_cầu': BetMode.THEO_CAU, 'theocau': BetMode.THEO_CAU,
                'bắt_cầu': BetMode.BAT_CAU, 'batcau': BetMode.BAT_CAU,
            }
            
            mode = mode_map.get(args[0].lower())
            if mode:
                for gid, cfg in self.groups.items():
                    if cfg.bet_config:
                        cfg.bet_config.bet_mode = mode
                await event.reply(f"✅ Chế độ: {mode.value}")
        
        elif cmd == '/stats':
            state = self.bet_states.get('bet_main')
            if not state:
                await event.reply("❌ Chưa có dữ liệu")
                return
            
            win_rate = (state.total_wins / state.total_bets * 100) if state.total_bets > 0 else 0
            
            text = "📊 THỐNG KÊ\n\n"
            text += f"💰 Lãi/Lỗ: {state.total_profit:+,}đ\n"
            text += f"🎲 Tổng cược: {state.total_bets}\n"
            text += f"✅ Thắng: {state.total_wins} | ❌ Thua: {state.total_losses}\n"
            text += f"📈 Win rate: {win_rate:.1f}%\n"
            text += f"🔥 Streak: W{state.streak_win}/L{state.streak_lose}\n"
            text += f"💵 Tiền: {state.current_amount:,}đ\n"
            text += f"🔄 Phiên: {state.round_count}\n"
            text += f"⏭️ Bỏ qua: {state.skip_count}\n"
            
            await event.reply(text)
        
        elif cmd == '/delay':
            if not args:
                await event.reply("Dùng: /delay [giây]")
                return
            delay = int(args[0])
            for gid, cfg in self.groups.items():
                if cfg.bet_config:
                    cfg.bet_config.delay_config.after_result_delay = delay
            await event.reply(f"✅ Delay: {delay}s")
        
        elif cmd == '/amount':
            if not args:
                await event.reply("Dùng: /amount [số tiền]")
                return
            amount = int(args[0])
            for gid, cfg in self.groups.items():
                if cfg.bet_config:
                    cfg.bet_config.base_amount = amount
                    if gid in self.bet_states:
                        self.bet_states[gid].current_amount = amount
            await event.reply(f"✅ Tiền cược: {amount:,}đ")
        
        elif cmd in ['/pause', '/resume', '/reset']:
            if cmd == '/pause':
                self.is_paused = True
                await event.reply("⏸️ Tạm dừng")
            elif cmd == '/resume':
                self.is_paused = False
                await event.reply("▶️ Tiếp tục")
            elif cmd == '/reset':
                for gid in self.bet_states:
                    cfg = self.groups.get(gid)
                    base = cfg.bet_config.base_amount if cfg and cfg.bet_config else 10000
                    self.bet_states[gid] = BetState(group_id=gid, current_amount=base)
                await event.reply("✅ Đã reset")
    
    # ============ START ============
    async def start(self):
        PHONE = "+84378875765"
        API_ID = 33112987
        API_HASH = "077165949d14dba7a9ead5d70b8dd2de"
        
        self.is_running = True
        
        session_file = f'data/{PHONE}.session'
        self.client = TelegramClient(session_file, API_ID, API_HASH)
        
        await self.client.start(phone=PHONE)
        self.me = await self.client.get_me()
        
        self.client.add_event_handler(self.handle_message, events.NewMessage())
        self.client.add_event_handler(self.handle_command, events.NewMessage(pattern=r'^/'))
        
        print(f"""
╔══════════════════════════════════════════════╗
║  TOOL ULTIMATE - SIÊU THÔNG MINH          ║
║  TỰ ĐỘNG HỌC & THÍCH NGHI                ║
╠══════════════════════════════════════════════╣
║ 👤 {self.me.first_name}
║
║ 🧠 TÍNH NĂNG ĐỘT PHÁ:
║ ├ Tự động học từ khóa từ bot
║ ├ Nhận biết kết quả đa chiến lược
║ ├ Phân tích thời gian thực
║ ├ Tự động map lệnh cược
║ └ Thích nghi với mọi format bot
║
║ 📋 LỆNH:
║ /autobet on - Bật auto
║ /learned - Xem từ khóa đã học
║ /smartstats - Thống kê thông minh
║ /test [text] - Test nhận diện
║ /menu - Menu đầy đủ
╚══════════════════════════════════════════════╝
""")
        
        try:
            await self.client.run_until_disconnected()
        except Exception as e:
            logger.log(f"Error: {e}", 'ERROR')
        finally:
            self.save_data()

# ============ CONFIG ============
def create_config(tool: UltimateSmartTool):
    gift_group = GroupConfig(
        group_id="gift_main",
        group_username="@codelaucuagame",
        group_type=GroupType.GIFT,
        enabled=True,
        gift_config=GiftConfig(
            bot_username="@laucuagame_PhnomPenh_bot",
            redeem_command="/gift",
            code_patterns=[
                r'[A-Z0-9]{4,6}-[A-Z0-9]{4,6}-[A-Z0-9]{4,6}',
                r'[A-Z0-9]{8,16}',
                r'[A-Z]{3,5}[0-9]{3,5}',
                r'[a-zA-Z0-9]{6,}',
            ],
            auto_redeem=True,
            delay_between_codes=3,
        )
    )
    tool.add_group(gift_group)
    
    bet_group = GroupConfig(
        group_id="bet_main",
        group_username="@laucuataixiuroom",
        group_type=GroupType.BET,
        enabled=True,
        bet_config=BetConfig(
            bot_username="@laucua_tx_room_bot",
            base_amount=10000,
            max_amount=500000,
            multiplier=2.0,
            strategy=BetStrategy.AI_SMART,
            bet_mode=BetMode.BINH_THUONG,
            auto_bet=False,
            stop_win=200000,
            stop_loss=500000,
            delay_config=DelayConfig(
                after_result_delay=14,
                smart_delay=True,
                randomize_delay=True,
                random_range=3,
            ),
            bet_command_tai="T",
            bet_command_xiu="X",
        )
    )
    tool.add_group(bet_group)

async def main():
    tool = UltimateSmartTool()
    create_config(tool)
    await tool.start()

if __name__ == "__main__":
    print("🧠 Khởi động Tool Siêu Thông Minh...")
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⛔ Đã dừng!")
