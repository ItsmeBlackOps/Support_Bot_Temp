
const sdk = require('node-appwrite');

/*
  'req' variable has:
    'headers' - object with request headers
    'payload' - request body
    'env' - object with environment variables

  'res' variable has:
    'send(text, status)' - function to return text response. Status code defaults to 200
    'json(obj, status)' - function to return JSON response. Status code defaults to 200

  'log' variable has:
    'print(text)' - function to print specific text to the console
    'error(text)' - function to print specific error to the console
*/

module.exports = async function ({ req, res, log, error }) {
    const client = new sdk.Client();
    const db = new sdk.Databases(client);
    const users = new sdk.Users(client);

    if (!req.variables['APPWRITE_FUNCTION_ENDPOINT'] || !req.variables['APPWRITE_FUNCTION_API_KEY']) {
        error('Environment variables are not set: APPWRITE_FUNCTION_ENDPOINT, APPWRITE_FUNCTION_API_KEY');
        return res.json({ success: false, message: 'Configuration error' }, 500);
    }

    client
        .setEndpoint(req.variables['APPWRITE_FUNCTION_ENDPOINT'])
        .setProject(req.variables['APPWRITE_FUNCTION_PROJECT_ID'])
        .setKey(req.variables['APPWRITE_FUNCTION_API_KEY']);

    const DATABASE_ID = 'main';
    const USERS_COLLECTION = 'users'; // Your custom users collection
    const TASKS_COLLECTION = 'tasks';

    try {
        const payload = JSON.parse(req.body);
        const event = req.headers['x-appwrite-event'];

        // Trigger on Task Create or Assignment Update
        if (!payload || !payload.$id) {
            return res.json({ success: false, message: 'Invalid payload' }, 400);
        }

        const task = payload;
        const creatorUserId = task.createdBy;
        const assignedUserId = task.assignedTo;

        // 1. Calculate Visibility Chain
        // We need to fetch the User Profile from our 'users' collection to find the manager

        // Helper to get chain for a user
        async function getManagerChain(userId) {
            let chain = [];
            let cleanUserId = userId; // Ensure this is the ID in 'users' collection (linked to Auth ID)

            // Find the user document using the Auth ID (stored as 'userId' attribute)
            // Or if 'createdBy' is the Document ID of the user, use that. 
            // Design says 'createdBy' is User ID. Let's assume it matches the Document ID in 'users' collection or we query by 'userId' attribute.
            // Best practice: Use Auth ID as Document ID for 'users' collection.

            let currentUserDoc;
            try {
                currentUserDoc = await db.getDocument(DATABASE_ID, USERS_COLLECTION, cleanUserId);
            } catch (e) {
                log(`User document not found for ID: ${cleanUserId}`);
                return [];
            }

            chain.push(cleanUserId); // Add self

            let currentManagerId = currentUserDoc.managerId;

            // Traverse up (limit to 5 levels to prevent infinite loops)
            let depth = 0;
            while (currentManagerId && depth < 5) {
                chain.push(currentManagerId);
                try {
                    const managerDoc = await db.getDocument(DATABASE_ID, USERS_COLLECTION, currentManagerId);
                    currentManagerId = managerDoc.managerId;
                } catch (e) {
                    log(`Manager document not found for ID: ${currentManagerId}`);
                    break;
                }
                depth++;
            }
            return chain;
        }

        const creatorChain = await getManagerChain(creatorUserId);
        let assigneeChain = [];
        if (assignedUserId) {
            assigneeChain = await getManagerChain(assignedUserId);
        }

        // Combine and Deduplicate
        const fullVisibilityList = [...new Set([...creatorChain, ...assigneeChain])];

        // Calculate Permissions
        // Role.user(id)
        const permissions = fullVisibilityList.map(uid => sdk.Permission.read(sdk.Role.user(uid)));

        // Always add the current user (function executor) or special roles if needed? 
        // No, Appwrite handles owner permissions. We are adding *additional* read permissions.
        // Wait, updateDocument overwrites permissions? Yes. So we must include the creator/owner if we want them to keep access, 
        // although typically 'create' permission implies owner. But explicit is safer for 'read'.

        // Also, we might want to allow update for the assignee?
        // Design said: "visible to...". Let's stick to Read first.

        // Apply Permissions
        await db.updateDocument(
            DATABASE_ID,
            TASKS_COLLECTION,
            task.$id,
            {
                visibleTo: fullVisibilityList // Update the cache field
            },
            permissions // Set the actual Document Security
        );

        log(`Updated permissions for Task ${task.$id}. Visibility: ${fullVisibilityList.join(', ')}`);

        return res.json({
            success: true,
            visibility: fullVisibilityList
        });

    } catch (err) {
        error('Error processing permissions: ' + err.message);
        return res.json({ success: false, error: err.message }, 500);
    }
};
