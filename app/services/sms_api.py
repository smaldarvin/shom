from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass
import httpx

from app.core.config import settings
from app.core.logger import log
from app.services.cache import cache


@dataclass
class NumberResult:
    success: bool
    order_id: Optional[str] = None
    phone_number: Optional[str] = None
    api_source: Optional[str] = None
    cost: Optional[int] = None
    error: Optional[str] = None


@dataclass
class SMSResult:
    success: bool
    code: Optional[str] = None
    status: str = "waiting"
    error: Optional[str] = None


@dataclass
class PriceInfo:
    available: bool
    count: int = 0
    price: int = 0
    cost: int = 0
    provider: str = ""


class BaseSMSAPI:
    def __init__(self, api_key: str, name: str):
        self.api_key = api_key
        self.name = name
        self.client = httpx.AsyncClient(timeout=30)
    
    async def close(self):
        await self.client.aclose()
    
    def _to_toman(self, ruble: float) -> int:
        """تبدیل روبل به تومان با نرخ روز"""
        return int(ruble * settings.RUBLE_TO_TOMAN)
    
    def _add_profit(self, cost: int) -> int:
        """اضافه کردن درصد سود"""
        return int(cost * (1 + settings.PROFIT_PERCENT / 100))


class SMSActivateAPI(BaseSMSAPI):
    BASE_URL = "https://api.sms-activate.org/stubs/handler_api.php"
    COUNTRY_MAP = {
        "ru": "0", "ua": "1", "kz": "2", "ph": "4", "id": "6",
        "vn": "10", "us": "12", "pl": "15", "uk": "16", "in": "22",
        "th": "52", "bd": "60", "ir": "62", "tr": "73", "fr": "78", "de": "86"
    }
    
    def __init__(self, api_key: str):
        super().__init__(api_key, "sms_activate")
    
    async def get_balance(self) -> float:
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "getBalance"
            })
            if "ACCESS_BALANCE" in resp.text:
                return float(resp.text.split(":")[1])
        except:
            pass
        return 0
    
    async def get_price(self, country: str, service: str) -> Optional[PriceInfo]:
        country_code = self.COUNTRY_MAP.get(country, country)
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "getPrices", "country": country_code
            })
            data = resp.json()
            if country_code in data and service in data[country_code]:
                info = data[country_code][service]
                cost = self._to_toman(float(info.get("cost", 0)))
                return PriceInfo(
                    available=int(info.get("count", 0)) > 0,
                    count=int(info.get("count", 0)),
                    cost=cost,
                    price=self._add_profit(cost),
                    provider=self.name
                )
        except:
            pass
        return PriceInfo(available=False, provider=self.name)
    
    async def get_number(self, country: str, service: str) -> NumberResult:
        country_code = self.COUNTRY_MAP.get(country, country)
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "getNumber",
                "service": service, "country": country_code
            })
            if "ACCESS_NUMBER" in resp.text:
                parts = resp.text.split(":")
                price = await self.get_price(country, service)
                return NumberResult(
                    success=True, order_id=parts[1], phone_number=parts[2],
                    api_source=self.name, cost=price.cost if price else 0
                )
            return NumberResult(success=False, error=resp.text)
        except Exception as e:
            return NumberResult(success=False, error=str(e))
    
    async def get_sms(self, order_id: str) -> SMSResult:
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "getStatus", "id": order_id
            })
            if "STATUS_OK" in resp.text:
                return SMSResult(success=True, code=resp.text.split(":")[1], status="received")
            if "STATUS_WAIT_CODE" in resp.text:
                return SMSResult(success=False, status="waiting")
        except:
            pass
        return SMSResult(success=False, status="unknown")
    
    async def cancel_order(self, order_id: str) -> bool:
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "setStatus", "id": order_id, "status": 8
            })
            return "ACCESS_CANCEL" in resp.text
        except:
            return False


class FiveSimAPI(BaseSMSAPI):
    BASE_URL = "https://5sim.net/v1"
    
    def __init__(self, api_key: str):
        super().__init__(api_key, "5sim")
        self.client.headers.update({
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json"
        })
    
    async def get_balance(self) -> float:
        try:
            resp = await self.client.get(f"{self.BASE_URL}/user/profile")
            return float(resp.json().get("balance", 0))
        except:
            return 0
    
    async def get_price(self, country: str, service: str) -> Optional[PriceInfo]:
        try:
            resp = await self.client.get(f"{self.BASE_URL}/guest/prices", params={
                "country": country, "product": service
            })
            data = resp.json()
            if data and country in data:
                for op, info in data[country].items():
                    if info.get("count", 0) > 0:
                        cost = self._to_toman(float(info.get("cost", 0)))
                        return PriceInfo(
                            available=True, count=info.get("count", 0),
                            cost=cost, price=self._add_profit(cost), provider=self.name
                        )
        except:
            pass
        return PriceInfo(available=False, provider=self.name)
    
    async def get_number(self, country: str, service: str) -> NumberResult:
        try:
            resp = await self.client.get(f"{self.BASE_URL}/user/buy/activation/{country}/any/{service}")
            if resp.status_code == 200:
                data = resp.json()
                if "phone" in data:
                    return NumberResult(
                        success=True, order_id=str(data["id"]), phone_number=data["phone"],
                        api_source=self.name, cost=self._to_toman(float(data.get("price", 0)))
                    )
        except Exception as e:
            return NumberResult(success=False, error=str(e))
        return NumberResult(success=False, error="خطا")
    
    async def get_sms(self, order_id: str) -> SMSResult:
        try:
            resp = await self.client.get(f"{self.BASE_URL}/user/check/{order_id}")
            data = resp.json()
            if data.get("sms"):
                return SMSResult(success=True, code=data["sms"][0]["code"], status="received")
            if data.get("status") == "PENDING":
                return SMSResult(success=False, status="waiting")
        except:
            pass
        return SMSResult(success=False, status="unknown")
    
    async def cancel_order(self, order_id: str) -> bool:
        try:
            resp = await self.client.get(f"{self.BASE_URL}/user/cancel/{order_id}")
            return resp.status_code == 200
        except:
            return False


class TigerSMSAPI(BaseSMSAPI):
    BASE_URL = "https://api.tiger-sms.com/stubs/handler_api.php"
    COUNTRY_MAP = {
        "ru": "0", "ua": "1", "kz": "2", "ph": "4", "id": "6",
        "vn": "10", "us": "12", "pl": "15", "uk": "16", "in": "22",
        "th": "52", "bd": "60", "ir": "62", "tr": "73", "fr": "78", "de": "86"
    }
    
    def __init__(self, api_key: str):
        super().__init__(api_key, "tiger")
    
    async def get_balance(self) -> float:
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "getBalance"
            })
            if "ACCESS_BALANCE" in resp.text:
                return float(resp.text.split(":")[1])
        except:
            pass
        return 0
    
    async def get_price(self, country: str, service: str) -> Optional[PriceInfo]:
        country_code = self.COUNTRY_MAP.get(country, country)
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "getPrices", "country": country_code
            })
            data = resp.json()
            if country_code in data and service in data[country_code]:
                info = data[country_code][service]
                cost = self._to_toman(float(info.get("cost", 0)))
                return PriceInfo(
                    available=int(info.get("count", 0)) > 0,
                    count=int(info.get("count", 0)),
                    cost=cost, price=self._add_profit(cost), provider=self.name
                )
        except:
            pass
        return PriceInfo(available=False, provider=self.name)
    
    async def get_number(self, country: str, service: str) -> NumberResult:
        country_code = self.COUNTRY_MAP.get(country, country)
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "getNumber",
                "service": service, "country": country_code
            })
            if "ACCESS_NUMBER" in resp.text:
                parts = resp.text.split(":")
                price = await self.get_price(country, service)
                return NumberResult(
                    success=True, order_id=parts[1], phone_number=parts[2],
                    api_source=self.name, cost=price.cost if price else 0
                )
        except Exception as e:
            return NumberResult(success=False, error=str(e))
        return NumberResult(success=False, error="خطا")
    
    async def get_sms(self, order_id: str) -> SMSResult:
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "getStatus", "id": order_id
            })
            if "STATUS_OK" in resp.text:
                return SMSResult(success=True, code=resp.text.split(":")[1], status="received")
            if "STATUS_WAIT_CODE" in resp.text:
                return SMSResult(success=False, status="waiting")
        except:
            pass
        return SMSResult(success=False, status="unknown")
    
    async def cancel_order(self, order_id: str) -> bool:
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "setStatus", "id": order_id, "status": 8
            })
            return "ACCESS_CANCEL" in resp.text
        except:
            return False


class GetSMSAPI(BaseSMSAPI):
    BASE_URL = "https://api.getsms.online/stubs/handler_api.php"
    COUNTRY_MAP = {
        "ru": "0", "ua": "1", "kz": "2", "ph": "4", "id": "6",
        "vn": "10", "us": "12", "pl": "15", "uk": "16", "in": "22",
        "th": "52", "bd": "60", "ir": "62", "tr": "73", "fr": "78", "de": "86"
    }
    
    def __init__(self, api_key: str):
        super().__init__(api_key, "getsms")
    
    async def get_balance(self) -> float:
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "getBalance"
            })
            if "ACCESS_BALANCE" in resp.text:
                return float(resp.text.split(":")[1])
        except:
            pass
        return 0
    
    async def get_price(self, country: str, service: str) -> Optional[PriceInfo]:
        country_code = self.COUNTRY_MAP.get(country, country)
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "getPrices", "country": country_code
            })
            data = resp.json()
            if country_code in data and service in data[country_code]:
                info = data[country_code][service]
                cost = self._to_toman(float(info.get("cost", 0)))
                return PriceInfo(
                    available=int(info.get("count", 0)) > 0,
                    count=int(info.get("count", 0)),
                    cost=cost, price=self._add_profit(cost), provider=self.name
                )
        except:
            pass
        return PriceInfo(available=False, provider=self.name)
    
    async def get_number(self, country: str, service: str) -> NumberResult:
        country_code = self.COUNTRY_MAP.get(country, country)
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "getNumber",
                "service": service, "country": country_code
            })
            if "ACCESS_NUMBER" in resp.text:
                parts = resp.text.split(":")
                price = await self.get_price(country, service)
                return NumberResult(
                    success=True, order_id=parts[1], phone_number=parts[2],
                    api_source=self.name, cost=price.cost if price else 0
                )
        except Exception as e:
            return NumberResult(success=False, error=str(e))
        return NumberResult(success=False, error="خطا")
    
    async def get_sms(self, order_id: str) -> SMSResult:
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "getStatus", "id": order_id
            })
            if "STATUS_OK" in resp.text:
                return SMSResult(success=True, code=resp.text.split(":")[1], status="received")
            if "STATUS_WAIT_CODE" in resp.text:
                return SMSResult(success=False, status="waiting")
        except:
            pass
        return SMSResult(success=False, status="unknown")
    
    async def cancel_order(self, order_id: str) -> bool:
        try:
            resp = await self.client.get(self.BASE_URL, params={
                "api_key": self.api_key, "action": "setStatus", "id": order_id, "status": 8
            })
            return "ACCESS_CANCEL" in resp.text
        except:
            return False


class SMSAPIManager:
    def __init__(self):
        self.providers: Dict[str, BaseSMSAPI] = {}
        self.priority_order: List[str] = []
    
    async def initialize(self):
        if settings.SMS_ACTIVATE_API_KEY:
            self.providers["sms_activate"] = SMSActivateAPI(settings.SMS_ACTIVATE_API_KEY)
            self.priority_order.append("sms_activate")
            log.info("✅ SMS-Activate فعال شد")
        
        if settings.TIGER_API_KEY:
            self.providers["tiger"] = TigerSMSAPI(settings.TIGER_API_KEY)
            self.priority_order.append("tiger")
            log.info("✅ Tiger-SMS فعال شد")
        
        if settings.FIVE_SIM_API_KEY:
            self.providers["5sim"] = FiveSimAPI(settings.FIVE_SIM_API_KEY)
            self.priority_order.append("5sim")
            log.info("✅ 5SIM فعال شد")
        
        if settings.GETSMS_API_KEY:
            self.providers["getsms"] = GetSMSAPI(settings.GETSMS_API_KEY)
            self.priority_order.append("getsms")
            log.info("✅ GetSMS فعال شد")
        
        if not self.providers:
            log.warning("⚠️ هیچ پنلی فعال نیست!")
    
    async def close(self):
        for p in self.providers.values():
            await p.close()
    
    async def get_all_balances(self) -> Dict[str, float]:
        result = {}
        for name, p in self.providers.items():
            result[name] = await p.get_balance()
        return result
    
    async def get_best_price(self, country: str, service: str) -> Optional[Tuple[PriceInfo, str]]:
        best = None
        best_name = None
        for name in self.priority_order:
            p = self.providers.get(name)
            if not p:
                continue
            try:
                price = await p.get_price(country, service)
                if price and price.available:
                    if best is None or price.cost < best.cost:
                        best = price
                        best_name = name
            except:
                continue
        if best and best_name:
            return best, best_name
        return None
    
    async def get_number(self, country: str, service: str, provider: str = None) -> NumberResult:
        if provider and provider in self.providers:
            result = await self.providers[provider].get_number(country, service)
            if result.success:
                return result
        
        best = await self.get_best_price(country, service)
        if best:
            price, name = best
            result = await self.providers[name].get_number(country, service)
            if result.success:
                return result
        
        for name in self.priority_order:
            p = self.providers.get(name)
            if not p:
                continue
            try:
                result = await p.get_number(country, service)
                if result.success:
                    return result
            except:
                continue
        
        return NumberResult(success=False, error="شماره موجود نیست")
    
    async def get_sms(self, order_id: str, api_source: str) -> SMSResult:
        p = self.providers.get(api_source)
        if p:
            return await p.get_sms(order_id)
        return SMSResult(success=False, error="پنل نامعتبر")
    
    async def cancel_order(self, order_id: str, api_source: str) -> bool:
        p = self.providers.get(api_source)
        if p:
            return await p.cancel_order(order_id)
        return False


sms_api = SMSAPIManager()