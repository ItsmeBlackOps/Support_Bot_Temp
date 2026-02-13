
const sdk = require('node-appwrite');
require('dotenv').config();

const client = new sdk.Client();
const databases = new sdk.Databases(client);

// Configuration
const ENDPOINT = process.env.APPWRITE_ENDPOINT;
const PROJECT_ID = process.env.APPWRITE_PROJECT_ID;
const API_KEY = process.env.APPWRITE_API_KEY;
const DATABASE_ID = 'main'; // ID for the main database

client
    .setEndpoint(ENDPOINT)
    .setProject(PROJECT_ID)
    .setKey(API_KEY);

const COLLECTIONS = [
    {
        id: 'users',
        name: 'Users',
        attributes: [
            { key: 'name', type: 'string', size: 128, required: true },
            { key: 'email', type: 'email', required: true },
            { key: 'team', type: 'enum', elements: ['Marketing', 'Technical'], required: true },
            { key: 'branch', type: 'string', size: 128, required: false },
            { key: 'role', type: 'enum', elements: ['User', 'TeamLead', 'AsstManager', 'Manager', 'GeneralManager'], required: true },
            { key: 'managerId', type: 'string', size: 36, required: false }, // User ID of manager
            { key: 'userId', type: 'string', size: 36, required: true }, // Auth User ID
        ]
    },
    {
        id: 'clients',
        name: 'Clients',
        attributes: [
            { key: 'name', type: 'string', size: 128, required: true },
            { key: 'fate', type: 'string', size: 64, required: true },
            { key: 'createdBy', type: 'string', size: 36, required: true },
            { key: 'assignedTo', type: 'string', size: 36, required: false },
            { key: 'teamOwner', type: 'string', size: 64, required: true },
        ]
    },
    {
        id: 'tasks',
        name: 'Tasks',
        attributes: [
            { key: 'title', type: 'string', size: 128, required: true },
            { key: 'description', type: 'string', size: 2048, required: false },
            { key: 'presetType', type: 'enum', elements: ['Preset1', 'Preset2', 'Preset3'], required: false },
            { key: 'status', type: 'enum', elements: ['Created', 'Assigned', 'InProgress', 'Completed'], required: true },
            { key: 'createdBy', type: 'string', size: 36, required: true },
            { key: 'assignedTo', type: 'string', size: 36, required: false },
            { key: 'visibleTo', type: 'string', size: 36, required: true, array: true }, // Array of User IDs
            // distinct relationship logic handled separately or via linkId
            { key: 'clientId', type: 'string', size: 36, required: true } // Manual link for simplicity or relationship
        ]
    },
    {
        id: 'notifications',
        name: 'Notifications',
        attributes: [
            { key: 'userId', type: 'string', size: 36, required: true },
            { key: 'message', type: 'string', size: 256, required: true },
            { key: 'type', type: 'enum', elements: ['TaskAssigned', 'ClientCreated', 'TaskUpdated'], required: true },
            { key: 'linkId', type: 'string', size: 36, required: true },
            { key: 'isRead', type: 'boolean', required: true, default: false },
        ]
    }
];

async function setup() {
    console.log('Starting Appwrite Setup...');

    // 1. Create Database
    try {
        await databases.get(DATABASE_ID);
        console.log(`Database '${DATABASE_ID}' already exists.`);
    } catch (error) {
        if (error.code === 404) {
            await databases.create(DATABASE_ID, 'Main Database');
            console.log(`Database '${DATABASE_ID}' created.`);
        } else {
            console.error('Error checking database:', error);
            return;
        }
    }

    // 2. Create Collections & Attributes
    for (const col of COLLECTIONS) {
        try {
            await databases.getCollection(DATABASE_ID, col.id);
            console.log(`Collection '${col.name}' already exists.`);
        } catch (error) {
            if (error.code === 404) {
                await databases.createCollection(DATABASE_ID, col.id, col.name);
                console.log(`Collection '${col.name}' created.`);
            } else {
                console.error(`Error checking collection '${col.name}':`, error);
                continue;
            }
        }

        // Create Attributes
        for (const attr of col.attributes) {
            try {
                // Check if attribute exists (simplified: just try create and catch 409)
                // Start creation
                if (attr.type === 'string') {
                    if (attr.array) {
                        await databases.createStringAttribute(DATABASE_ID, col.id, attr.key, attr.size, attr.required, undefined, true);
                    } else {
                        await databases.createStringAttribute(DATABASE_ID, col.id, attr.key, attr.size, attr.required);
                    }
                } else if (attr.type === 'email') {
                    await databases.createEmailAttribute(DATABASE_ID, col.id, attr.key, attr.required);
                } else if (attr.type === 'enum') {
                    await databases.createEnumAttribute(DATABASE_ID, col.id, attr.key, attr.elements, attr.required);
                } else if (attr.type === 'boolean') {
                    await databases.createBooleanAttribute(DATABASE_ID, col.id, attr.key, attr.required, attr.default);
                }

                console.log(`Attribute '${attr.key}' created in '${col.name}'.`);
            } catch (error) {
                if (error.code === 409) {
                    // Attribute already exists, ignore
                    // console.log(`Attribute '${attr.key}' already exists in '${col.name}'.`);
                } else {
                    console.error(`Error creating attribute '${attr.key}' in '${col.name}':`, error);
                }
            }
            // Wait a bit to avoid rate limits
            await new Promise(resolve => setTimeout(resolve, 200));
        }
    }
    console.log('Setup Complete!');
}

setup();
