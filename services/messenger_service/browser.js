import { chromium } from 'playwright';
import dotenv from 'dotenv';
import fs from 'fs';
import path from 'path';

dotenv.config();

// Путь зафиксирован под Docker-структуру и имя файла, которое ищет сервис
function getStorageStatePath(accountName = 'main') {
    return path.resolve(process.cwd(), 'auth', `${accountName}.json`);
}

export async function createBrowserContext(accountName = 'main') {
    const storageStatePath = getStorageStatePath(accountName);
    const authDir = path.dirname(storageStatePath);

    if (!fs.existsSync(authDir)) {
        fs.mkdirSync(authDir, { recursive: true });
    }

    console.log(`🚀 Запуск браузера для аккаунта: ${accountName}`);

    const browser = await chromium.launch({
        headless: process.env.HEADLESS === 'true',
        args: [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-blink-features=AutomationControlled',
            '--disable-features=IsolateOrigins,site-per-process',
            '--start-maximized',
        ],
    });

    const contextOptions = {
        viewport: { width: 1366, height: 900 },
        userAgent:
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36',
    };

    if (fs.existsSync(storageStatePath)) {
        console.log(`📂 Используем сохранённую сессию: ${accountName} (${storageStatePath})`);
        contextOptions.storageState = storageStatePath;
    } else {
        console.log(`⚠️ Сессия по пути ${storageStatePath} не найдена`);
    }

    const context = await browser.newContext(contextOptions);
    const page = await context.newPage();

    await page.addInitScript(() => {
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined,
        });
    });

    await page.goto('https://www.avito.ru', {
        waitUntil: 'domcontentloaded',
        timeout: 60000,
    });

    console.log(`✅ Браузер запущен: ${accountName}`);

    return {
        browser,
        context,
        page,
        accountName,
        storageStatePath,
    };
}

export async function saveStorageState(context, accountName = 'main') {
    const storageStatePath = getStorageStatePath(accountName);
    const authDir = path.dirname(storageStatePath);

    if (!fs.existsSync(authDir)) {
        fs.mkdirSync(authDir, { recursive: true });
    }

    await context.storageState({ path: storageStatePath });

    console.log(`✅ Сессия сохранена: ${accountName} в ${storageStatePath}`);
}