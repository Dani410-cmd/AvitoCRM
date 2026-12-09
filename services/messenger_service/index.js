import { createBrowserContext } from './browser.js';
import { scanAndProcessChats } from './parser.js';

// Утилита для задержки
const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));

async function runAccountLoop(accountName) {
    console.log(`\n👤 Инициализация аккаунта: ${accountName}`);
    
    // Создаем браузер ОДИН раз для этого аккаунта
    const { browser, context, page } = await createBrowserContext(accountName);

    try {
        // Бесконечный цикл для конкретного аккаунта
        while (true) {
            console.log(`\n🔄 [${accountName}] Начало проверки: ${new Date().toLocaleTimeString()}`);
            
            try {
                // Обрабатываем чаты (ограничим 10 для теста)
                // Если хочешь обработать все, просто убери фильтр или ограничение в parser.js
                await scanAndProcessChats(page, accountName);
            } catch (error) {
                console.error(`❌ Ошибка внутри цикла парсинга ${accountName}:`, error);
            }

            console.log(`⏳ [${accountName}] Пауза 5 минут...`);
            await sleep(5 * 60 * 1000); // 5 минут
        }
    } catch (criticalError) {
        console.error(`🚨 Критическая ошибка аккаунта ${accountName}:`, criticalError);
    } finally {
        await browser.close();
    }
}

async function main() {
    console.log('🚀 Avito Chat Parser запущен в режиме цикла\n');
    const accounts = (process.env.AVITO_ACCOUNTS || 'main').split(',').map(s => s.trim());

    // Запускаем цикл для каждого аккаунта параллельно
    await Promise.all(accounts.map(acc => runAccountLoop(acc)));
}

main();