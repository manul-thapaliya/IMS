from enum import Enum


class UserRole(str, Enum):
    SUPERADMIN = "superadmin"
    ADMIN = "admin"
    MANAGER = "manager"
    VIEWER = "viewer"
    

class MaterialCategory(str, Enum):
    BALUWA = "baluwa"
    GITTI = "gitti"
    ROD = "rod"
    CEMENT = "cement"
    BAMBOO = "bamboo"
    BRICK = "brick"
    OTHER = "other"


class MaterialUnit(str, Enum):
    PIECE = "piece"
    BAG = "bag"
    KG = "kg"
    TON = "ton"
    CFT = "cft"
    METER = "meter"
    FEET = "feet"
    TRIP = "trip"
    OTHER = "other" 
    
class PurchaseStatus(str, Enum):
    COMPLETED = "completed"
    REVERSED = "reversed"


class AdjustmentType(str, Enum):
    DAMAGED = "damaged"
    OTHER = "other"       

class SaleStatus(str, Enum):
    COMPLETED = "completed"
    REVERSED = "reversed"    
    
class TransactionDirection(str, Enum):
    IN = "in"
    OUT = "out"


class TransactionType(str, Enum):
    SALE_PAYMENT = "sale_payment"
    CUSTOMER_PAYMENT = "customer_payment"
    PURCHASE_PAYMENT = "purchase_payment"
    TRANSPORTATION = "transportation"
    LABOUR = "labour"
    OTHER_EXPENSE = "other_expense"
    OPENING_BALANCE = "opening_balance"
    CAPITAL_ADDITION = "capital_addition"
    OWNER_WITHDRAWAL = "owner_withdrawal"


class PaymentMethod(str, Enum):
    CASH = "cash"
    BANK_TRANSFER = "bank_transfer"
    CHEQUE = "cheque"
    DIGITAL = "digital"    