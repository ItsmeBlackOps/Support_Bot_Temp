
const sdk = require('node-appwrite');

module.exports = async function ({ req, res, log, error }) {
    const client = new sdk.Client();
    const db = new sdk.Databases(client);

    if (!req.variables['APPWRITE_FUNCTION_ENDPOINT'] || !req.variables['APPWRITE_FUNCTION_API_KEY']) {
        error('Configuration error: Missing env vars');
        return res.json({ success: false, message: 'Configuration error' }, 500);
    }

    client
        .setEndpoint(req.variables['APPWRITE_FUNCTION_ENDPOINT'])
        .setProject(req.variables['APPWRITE_FUNCTION_PROJECT_ID'])
        .setKey(req.variables['APPWRITE_FUNCTION_API_KEY']);

    const DATABASE_ID = 'main';
    const NOTIFICATIONS_COLLECTION = 'notifications';
    const USERS_COLLECTION = 'users';

    try {
        const payload = JSON.parse(req.body);
        const event = req.headers['x-appwrite-event'];
        // Event format: databases.[id].collections.[id].documents.[id].create/update

        if (!payload || !payload.$id) {
            return res.json({ success: false }, 200);
        }

        const task = payload;

        // Helper to get chain (duplicated logic - could be shared lib in real app)
        async function getManagerChain(userId) {
            let chain = [];
            let currentId = userId;
            let depth = 0;
            while (currentId && depth < 5) {
                try {
                    const user = await db.getDocument(DATABASE_ID, USERS_COLLECTION, currentId);
                    if (user.managerId) {
                        chain.push(user.managerId);
                        currentId = user.managerId;
                    } else {
                        break;
                    }
                } catch (e) {
                    break;
                }
                depth++;
            }
            return chain;
        }

        let recipients = [];
        let message = '';
        let type = '';

        if (event.includes('.create')) {
            // Task Created
            const creatorId = task.createdBy;
            // Notify chain above creator
            const chain = await getManagerChain(creatorId);
            recipients = chain;
            message = `New Task Created: ${task.title}`;
            type = 'TaskCreated';
        } else if (event.includes('.update')) {
            // Check if assignedTo changed?
            // Since we don't have 'previous' state easily available in payload (unless configured in Appwrite to send diffs - not standard yet), 
            // we might rely on client-side flag or check if 'assignedTo' exists.
            // Simplification: If assignedTo is present and likely changed (or just notify anyway on significant update)
            if (task.assignedTo) {
                const assigneeId = task.assignedTo;
                const chain = await getManagerChain(assigneeId);
                recipients = [assigneeId, ...chain];
                message = `Task Assigned: ${task.title}`;
                type = 'TaskAssigned';
            }
        }

        // Send Notifications
        for (const userId of recipients) {
            await db.createDocument(
                DATABASE_ID,
                NOTIFICATIONS_COLLECTION,
                sdk.ID.unique(),
                {
                    userId: userId,
                    message: message,
                    type: type,
                    linkId: task.$id,
                    isRead: false
                }
            );
        }

        log(`Sent notifications to ${recipients.length} users.`);
        return res.json({ success: true, recipients: recipients.length });

    } catch (err) {
        error('Notification Error: ' + err.message);
        return res.json({ success: false, error: err.message }, 500);
    }
};
