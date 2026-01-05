# -*- coding: UTF-8 -*-
# @Project ：langmanus 
# @FileName ：test_browser.py
# @Author ：dingtianlu
# @Date ：2025/12/25 10:38
# @Function  :
import asyncio

from browser_use import Agent, ChatBrowserUse
from browser_use.llm.openai.chat import ChatOpenAI
from dotenv import load_dotenv
from browser_use import Browser


async def main():
    # 初始化模型 (Qwen-VL)
    # llm = ChatOpenAI(
    #     base_url='http://10.8.3.58:30001/v1',
    #     model='qwen3-vl-plus',
    # )
    llm = ChatOpenAI(base_url="http://10.8.3.58:30001/v1", api_key="sk-0nyUm7KvihWzygm11e7e5d47640841Bc9e892cA51957D890", model="qwen3-vl-plus")
    # 初始化浏览器配置
    browser = Browser(
        executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    )

    # 创建 Agent
    agent = Agent(
        task="Search for latest news about AI",
        llm=llm,
        use_vision=True,
        browser=browser,
    )

    try:
        result = await agent.run()
        print(f"Task Result: {result}")
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
