/**
 * Shelby Protocol Storage Microservice
 * =====================================
 * Express server that bridges the Python FastAPI backend
 * with Shelby's TypeScript SDK for decentralized blob storage.
 */

import express from "express";
import cors from "cors";
import { config } from "dotenv";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";
import {
    Account,
    Ed25519Account,
    Ed25519PrivateKey,
    Network,
} from "@aptos-labs/ts-sdk";
import { ShelbyNodeClient } from "@shelby-protocol/sdk/node";

// Load .env from parent directory
const __dirname = dirname(fileURLToPath(import.meta.url));
config({ path: resolve(__dirname, "../../.env") });

// ==================== Configuration ====================

const PORT = parseInt(process.env.SHELBY_SERVICE_PORT || "3001");
const SHELBY_PRIVATE_KEY = process.env.SHELBY_PRIVATE_KEY || "";
const SHELBY_API_KEY = process.env.SHELBY_API_KEY || "";
const SHELBY_NETWORK = (process.env.SHELBY_NETWORK || "testnet") as "testnet" | "devnet";
const DEFAULT_EXPIRATION_DAYS = 30;

// ==================== Shelby Client Setup ====================

let shelbyClient: ShelbyNodeClient | null = null;
let account: Ed25519Account | null = null;
let accountAddress: string = "";
let isConfigured = false;

function initializeShelby(): void {
    try {
        if (!SHELBY_PRIVATE_KEY) {
            console.warn(
                "⚠️  SHELBY_PRIVATE_KEY not set. Shelby features disabled."
            );
            console.warn(
                "   Generate a key: https://docs.shelby.xyz/sdks/typescript/node/guides/uploading-file"
            );
            return;
        }

        // Initialize Aptos account
        account = new Ed25519Account({
            privateKey: new Ed25519PrivateKey(SHELBY_PRIVATE_KEY),
        });
        accountAddress = account.accountAddress.toString();

        // Initialize Shelby client
        const networkMap = {
            testnet: Network.TESTNET,
            devnet: Network.DEVNET,
        };

        shelbyClient = new ShelbyNodeClient({
            network: networkMap[SHELBY_NETWORK] || Network.TESTNET,
            ...(SHELBY_API_KEY ? { apiKey: SHELBY_API_KEY } : {}),
        });

        isConfigured = true;
        console.log(`✅ Shelby client initialized`);
        console.log(`   Network: ${SHELBY_NETWORK}`);
        console.log(`   Account: ${accountAddress}`);
    } catch (error: any) {
        console.error("❌ Shelby initialization failed:", error.message);
        isConfigured = false;
    }
}

// ==================== Helper Functions ====================

function requireShelby(
    res: express.Response
): { client: ShelbyNodeClient; signer: Ed25519Account } | null {
    if (!isConfigured || !shelbyClient || !account) {
        res.status(503).json({
            error: "Shelby not configured",
            message:
                "Set SHELBY_PRIVATE_KEY in .env file. Visit https://docs.shelby.xyz/protocol/quickstart",
        });
        return null;
    }
    return { client: shelbyClient, signer: account };
}

function getExpirationMicros(days: number): number {
    return (Date.now() + days * 24 * 60 * 60 * 1000) * 1000;
}

// ==================== Express App ====================

const app = express();
app.use(cors());
app.use(express.json({ limit: "50mb" }));

// ---------- Health Check ----------

app.get("/health", (_req, res) => {
    res.json({
        status: "running",
        shelby_configured: isConfigured,
        account_address: accountAddress || null,
        network: SHELBY_NETWORK,
        timestamp: new Date().toISOString(),
    });
});

// ---------- Upload Blob ----------

app.post("/upload", async (req, res) => {
    const shelby = requireShelby(res);
    if (!shelby) return;

    try {
        const {
            data,
            blobName,
            expirationDays = DEFAULT_EXPIRATION_DAYS,
        } = req.body;

        if (!data || !blobName) {
            res.status(400).json({ error: "Missing required fields: data, blobName" });
            return;
        }

        // Convert base64 or string data to Buffer
        const blobData = Buffer.from(data, "base64");

        const result = await shelby.client.upload({
            signer: shelby.signer,
            blobData,
            blobName,
            expirationMicros: getExpirationMicros(expirationDays),
        });

        console.log(`📤 Uploaded: ${blobName} (${blobData.length} bytes)`);

        res.json({
            success: true,
            blobName,
            size: blobData.length,
            transactionHash: result.transaction.hash,
            expirationDays,
            account: accountAddress,
            downloadUrl: `https://api.shelbynet.shelby.xyz/shelby/v1/blobs/${accountAddress}/${blobName}`,
        });
    } catch (error: any) {
        console.error("Upload error:", error.message);
        res.status(500).json({ error: "Upload failed", message: error.message });
    }
});

// ---------- Download Blob ----------

app.get("/download/:blobName(*)", async (req, res) => {
    const shelby = requireShelby(res);
    if (!shelby) return;

    try {
        const { blobName } = req.params;
        const ownerAddress = (req.query.owner as string) || accountAddress;

        const blob = await shelby.client.download({
            account: ownerAddress,
            blobName,
        });

        console.log(`📥 Downloaded: ${blobName} (${blob.contentLength} bytes)`);

        // Stream the blob data
        res.setHeader("Content-Type", "application/octet-stream");
        res.setHeader(
            "Content-Disposition",
            `attachment; filename="${blobName.split("/").pop()}"`
        );
        if (blob.contentLength) {
            res.setHeader("Content-Length", blob.contentLength.toString());
        }

        blob.stream.pipe(res);
    } catch (error: any) {
        console.error("Download error:", error.message);
        res.status(500).json({ error: "Download failed", message: error.message });
    }
});

// ---------- List Blobs ----------

app.get("/list", async (req, res) => {
    const shelby = requireShelby(res);
    if (!shelby) return;

    try {
        const ownerAddress = (req.query.owner as string) || accountAddress;

        // Use coordination client to list blobs
        const blobs = await shelby.client.coordination.getAccountBlobs({
            accountAddress: ownerAddress,
        });

        console.log(`📋 Listed ${blobs.length} blobs for ${ownerAddress}`);

        res.json({
            account: ownerAddress,
            blobs: blobs.map((blob: any) => ({
                name: blob.blobName || blob.name,
                size: blob.size,
                expiration: blob.expiration,
                merkleRoot: blob.merkleRoot,
            })),
            count: blobs.length,
        });
    } catch (error: any) {
        console.error("List error:", error.message);
        res.status(500).json({ error: "List failed", message: error.message });
    }
});

// ---------- Backup Conversations ----------

app.post("/backup/conversations", async (req, res) => {
    const shelby = requireShelby(res);
    if (!shelby) return;

    try {
        const { conversations } = req.body;

        if (!conversations) {
            res.status(400).json({ error: "Missing conversations data" });
            return;
        }

        const timestamp = new Date().toISOString().replace(/[:.]/g, "-");
        const blobName = `backups/conversations/${timestamp}.json`;
        const blobData = Buffer.from(JSON.stringify(conversations, null, 2));

        const result = await shelby.client.upload({
            signer: shelby.signer,
            blobData,
            blobName,
            expirationMicros: getExpirationMicros(90), // 90 days
        });

        console.log(
            `💾 Conversations backed up: ${blobName} (${blobData.length} bytes)`
        );

        res.json({
            success: true,
            blobName,
            size: blobData.length,
            transactionHash: result.transaction.hash,
            conversationCount: Array.isArray(conversations)
                ? conversations.length
                : Object.keys(conversations).length,
        });
    } catch (error: any) {
        console.error("Backup conversations error:", error.message);
        res
            .status(500)
            .json({ error: "Backup failed", message: error.message });
    }
});

// ---------- Backup Knowledge Base ----------

app.post("/backup/knowledge-base", async (req, res) => {
    const shelby = requireShelby(res);
    if (!shelby) return;

    try {
        const { chunks } = req.body;

        if (!chunks) {
            res.status(400).json({ error: "Missing knowledge base chunks data" });
            return;
        }

        const timestamp = new Date().toISOString().replace(/[:.]/g, "-");
        const blobName = `backups/knowledge-base/${timestamp}.json`;
        const blobData = Buffer.from(JSON.stringify(chunks, null, 2));

        const result = await shelby.client.upload({
            signer: shelby.signer,
            blobData,
            blobName,
            expirationMicros: getExpirationMicros(90), // 90 days
        });

        console.log(
            `💾 Knowledge base backed up: ${blobName} (${blobData.length} bytes)`
        );

        res.json({
            success: true,
            blobName,
            size: blobData.length,
            transactionHash: result.transaction.hash,
            chunkCount: Array.isArray(chunks) ? chunks.length : 0,
        });
    } catch (error: any) {
        console.error("Backup KB error:", error.message);
        res
            .status(500)
            .json({ error: "Backup failed", message: error.message });
    }
});

// ---------- Store Business Config ----------

app.post("/backup/config", async (req, res) => {
    const shelby = requireShelby(res);
    if (!shelby) return;

    try {
        const { config: businessConfig } = req.body;

        if (!businessConfig) {
            res.status(400).json({ error: "Missing config data" });
            return;
        }

        const blobName = "config/business_config.json";
        const blobData = Buffer.from(JSON.stringify(businessConfig, null, 2));

        const result = await shelby.client.upload({
            signer: shelby.signer,
            blobData,
            blobName,
            expirationMicros: getExpirationMicros(365), // 1 year
        });

        console.log(
            `💾 Business config backed up: ${blobName} (${blobData.length} bytes)`
        );

        res.json({
            success: true,
            blobName,
            size: blobData.length,
            transactionHash: result.transaction.hash,
        });
    } catch (error: any) {
        console.error("Backup config error:", error.message);
        res
            .status(500)
            .json({ error: "Backup failed", message: error.message });
    }
});

// ---------- Account Info ----------

app.get("/account", async (req, res) => {
    const shelby = requireShelby(res);
    if (!shelby) return;

    try {
        res.json({
            address: accountAddress,
            network: SHELBY_NETWORK,
            configured: true,
            explorerUrl: `https://explorer.shelby.xyz/testnet/account/${accountAddress}`,
        });
    } catch (error: any) {
        res
            .status(500)
            .json({ error: "Account info failed", message: error.message });
    }
});

// ==================== Start Server ====================

initializeShelby();

app.listen(PORT, () => {
    console.log(`\n🚀 Shelby Storage Service running on port ${PORT}`);
    console.log(`   Health: http://localhost:${PORT}/health`);
    console.log(`   Shelby: ${isConfigured ? "✅ Connected" : "⚠️  Not configured"}\n`);
});

export default app;
