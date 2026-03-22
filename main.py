from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import numpy as np

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class ExpenseItem(BaseModel):
    id: str
    name: str
    type: str
    amount: float = 0.0
    min: float = 0.0
    max: float = 0.0
    frequency: str = "daily"
    dayOfCharge: int = 1
    probabilityPerDay: float = 0.0

class ScenarioConfig(BaseModel):
    initialBalance: float
    daysToSimulate: int = 30
    expenses: list[ExpenseItem]

@app.get("/")
def read_root():
    return {"message": "Hello Liverpool! UniBudget 引擎运转中！"}

@app.post("/api/simulate")
def simulate_budget(config: ScenarioConfig):
    conf = config.dict()
    iterations = 1000
    days = conf['daysToSimulate']
    
    daily_balances = np.zeros((iterations, days))
    current_balance = np.full(iterations, conf['initialBalance'], dtype=float)
    
    for day in range(days):
        daily_expense = np.zeros(iterations)
        
        for exp in conf['expenses']:
            if exp['type'] == 'fixed':
                if (day + 1) == exp['dayOfCharge'] and exp['frequency'] == 'monthly':
                    daily_expense += exp['amount']
            elif exp['type'] == 'variable':
                if exp['frequency'] == 'daily':
                    daily_expense += np.random.uniform(exp['min'], exp['max'], iterations)
            elif exp['type'] == 'sporadic':
                trigger = np.random.random(iterations) < exp['probabilityPerDay']
                amount = np.random.uniform(exp['min'], exp['max'], iterations)
                daily_expense += trigger * amount
                
        current_balance -= daily_expense
        daily_balances[:, day] = current_balance

    # 统计最终结果
    bankrupt_simulations = np.any(daily_balances < 0, axis=1)
    bankruptcy_prob = np.mean(bankrupt_simulations) * 100
    final_balances = daily_balances[:, -1]
    
    # 🌟 核心升级：计算每天的轨迹分布，供前端画图 🌟
    median_trajectory = np.percentile(daily_balances, 50, axis=0) # 50%的中间情况
    worst_trajectory = np.percentile(daily_balances, 10, axis=0)  # 10%的最差情况
    best_trajectory = np.percentile(daily_balances, 90, axis=0)   # 90%的最好情况
    
    return {
        "status": "success",
        "bankruptcy_probability": round(bankruptcy_prob, 2),
        "median_balance": round(np.median(final_balances), 2),
        "worst_case": round(np.min(final_balances), 2),
        "best_case": round(np.max(final_balances), 2),
        # 打包图表数据
        "chart_data": {
            "days": list(range(1, days + 1)),
            "median": [round(x, 2) for x in median_trajectory],
            "worst": [round(x, 2) for x in worst_trajectory],
            "best": [round(x, 2) for x in best_trajectory]
        }
    }