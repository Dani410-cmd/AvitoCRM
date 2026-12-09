import { createBrowserContext, saveStorageState } from './browser.js';

const accountName = process.argv[2] || 'main';

async function login() {
    console.log(`🚀 Логин для аккаунта: ${accountName}`);

    // Вызываем твою оригинальную функцию, пути под капотом подхватятся из browser.js
    const { browser, context, page } =
        await createBrowserContext(accountName);

    try {
        await page.goto('https://www.avito.ru', {
            waitUntil: 'domcontentloaded',
            timeout: 90000,
        });

        await page.waitForTimeout(5000);

        console.log('\n👤 Войди в нужный аккаунт Авито.');
        console.log('После входа нажми Enter в консоли.\n');

        process.stdin.once('data', async () => {
            console.log('\n💾 Сохраняю сессию...');

            await saveStorageState(context, accountName);

            console.log(
                `🎉 Сессия аккаунта "${accountName}" сохранена`
            );

            await browser.close();
            process.exit(0);
        });
    } catch (error) {
        console.error('❌ Ошибка:', error.message);
        await browser.close();
    }
}

login();