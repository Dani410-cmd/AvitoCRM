import crypto from 'crypto';

function createMessageHash(chatId, message) {
    return crypto
        .createHash('sha256')
        .update([
            chatId,
            message.date || '',
            message.sender || '',
            message.time || '',
            message.text || ''
        ].join('|'))
        .digest('hex');
}

async function parseMessagesFromDOM(page) {
    const rawMessages = await page.$$eval('[data-marker="message"]', nodes => {
        return nodes.map((node, index) => {
            const className = node.className || '';

            const textNode = node.querySelector('[data-marker="messageText"]');
            const timeNode = node.querySelector('time');
            const imageNode = node.querySelector('[data-marker="messageImage/preview"]');

            let sender = 'unknown';

            if (className.includes('message-base-module-left')) {
                sender = 'client';
            }

            if (className.includes('message-base-module-right')) {
                sender = 'manager';
            }

            return {
                index,
                sender,
                text: textNode ? textNode.innerText.trim() : '',
                time: timeNode ? timeNode.innerText.trim() : null,
                datetime: timeNode ? timeNode.getAttribute('datetime') : null,
                has_image: Boolean(imageNode),
            };
        });
    });

    return rawMessages
    .filter(message => message.text || message.has_image)
    .filter(message => !isAvitoSystemMessage(message.text))
    .map(message => ({
        sender: message.sender,
        text: message.text || '[image]',
        time: message.time,
        datetime: message.datetime,
    }));
}

async function parseChatsListFromDOM(page) {
    return await page.$$eval('[data-marker="channels/channel"]', nodes => {
        return nodes.map((node, index) => {
            const linkNode = node.closest('a[data-marker="channels/channelLink"]');

            const titleNode = node.querySelector('[data-marker="channels/user-title"]');
            const itemTitleNode = node.querySelector('[data-marker="channels/item-title"]');
            const priceNode = node.querySelector('[data-marker="channels/item-price"]');
            const lastMessageNode = node.querySelector('[data-marker="channels/last-message"]');
            const timeNode = node.querySelector('[data-marker="channels/channel-datetime"]');

            const href = linkNode ? linkNode.href : null;
            const chatId = node.getAttribute('data-id') || href || `chat_${index}`;
                        
            const preview = lastMessageNode ? lastMessageNode.innerText.trim() : null;

            return {
                chat_id: chatId,
                url: href,
                title: titleNode ? titleNode.innerText.trim() : `Чат ${index + 1}`,
                listing: itemTitleNode ? itemTitleNode.innerText.trim() : null,
                price: priceNode ? priceNode.innerText.trim() : null,
                preview,
                last_time: timeNode ? timeNode.innerText.trim() : null,
                last_datetime: timeNode ? timeNode.getAttribute('datetime') : null,
                is_empty_lead: preview
                    ? preview.includes('Пользователь создал чат')
                    : false,
            };
        });
    });
}

async function collectAllChatsFromDOM(page) {
    const chatsById = new Map();

    for (let i = 0; i < 20; i++) {
        const chats = await parseChatsListFromDOM(page);

        for (const chat of chats) {
            const title = (chat.title || '').toLowerCase();

            if (!chat.chat_id.startsWith('u2i-')) continue;
            if (!chat.url) continue;
            if (title.includes('авито')) continue;

            chatsById.set(chat.chat_id, chat);
        }

        await page.mouse.wheel(0, 900);
        await page.waitForTimeout(1000);
    }

    return [...chatsById.values()];
}

function isAvitoSystemMessage(text) {
    const value = String(text || '').toLowerCase();

    const patterns = [
        'не переходите в другие мессенджеры',
        'злоумышленники',
        'поддельный чек',
        'поддельный сайт',
        'подозрительных ссылок',
        '{{deliverysafetylink}}',
        'общайтесь в чатах на авито',
        'если встретите мошенника',
        'авито доставка',
    ];

    return patterns.some(pattern => value.includes(pattern));
}

export async function scanAndProcessChats(page, accountName = 'main') {
    console.log('\n' + '═'.repeat(60));
    console.log('🚀 [Messenger] Запуск процесса парсинга: ' + new Date().toLocaleString());
    console.log('═'.repeat(60));

    await page.goto('https://www.avito.ru/profile/messenger', {
        waitUntil: 'domcontentloaded',
        timeout: 60000,
    });

    await page.waitForTimeout(5000);

    const domChats = await collectAllChatsFromDOM(page);
    
    // Ограничиваем список первыми 10 чатами
    const chatsToProcess = domChats.slice(0, 10);

    console.log(`📊 Всего найдено чатов: ${domChats.length}`);
    console.log(`🎯 Обрабатываем (лимит 10): ${chatsToProcess.length}`);

    const allResults = [];

    // Внутри scanAndProcessChats, там где идет перебор чатов:
for (const [index, selectedChat] of chatsToProcess.entries()) {
    const chatNum = (index + 1).toString().padStart(2, '0');
    console.log(`\n🔹 [${chatNum}/10] Обработка чата: ${selectedChat.title}`);

    await page.goto(selectedChat.url, {
        waitUntil: 'domcontentloaded',
        timeout: 60000,
    });

    await page.waitForTimeout(3000);

    // Парсим сообщения прямо с Авито
    const domMessages = await parseMessagesFromDOM(page);

    // Маппим их в формат, который ожидает FastAPI (наш шлюз)
    const syncMessages = domMessages.map(message => ({
        text: message.text || '[image]',
        direction: message.sender === 'client' ? 'incoming' : 'outcome'
    }));

    // Формируем payload
    const webhookPayload = {
        event_type: 'avito_bulk_sync',
        payload: {
            chat_id: `${accountName}:${selectedChat.chat_id}`,
            username: selectedChat.title,
            messages: syncMessages
        }
    };

    // Отправляем в шлюз
    const GATEWAY_URL = 'http://gateway_service:8000/webhooks/avito';
    try {
        console.log(`   📤 Отправка ${syncMessages.length} сообщений в CRM...`);
        const response = await fetch(GATEWAY_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(webhookPayload)
        });

        if (response.ok) {
            const resData = await response.json();
            console.log(`   ✅ Успешно! Новых сообщений в базе: ${resData.synced}`);
        } else {
            console.error(`   ❌ Ошибка шлюза: ${response.status}`);
        }
    } catch (fetchError) {
        console.error(`   ❌ Не удалось связаться с CRM:`, fetchError.message);
    }
}

    console.log('\n' + '═'.repeat(60));
    console.log('🏁 [Messenger] Парсинг завершен.');
    console.log('═'.repeat(60) + '\n');
    
    return allResults;
}