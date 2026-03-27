#!/usr/bin/env python3
from pathlib import Path
import re
import shutil
import time

DIST_DIR = Path("/usr/lib/node_modules/openclaw/dist")

HELPER_ANCHOR = 'const registerTelegramHandlers = ({ cfg, accountId, bot, opts, telegramTransport, runtime, mediaMaxBytes, telegramCfg, allowFrom, groupAllowFrom, resolveGroupPolicy, resolveTelegramGroupConfig, shouldSkipUpdate, processMessage, logger }) => {'
HANDLE_ANCHOR = 'const handleInboundMessageLike = async (event) => {'
PROCESS_ANCHOR = 'await processInboundMessage({'

HELPER_START = "// TELEGRAM_ADMIN_GUARD_START"
HELPER_END = "// TELEGRAM_ADMIN_GUARD_END"
CALL_START = "// TELEGRAM_ADMIN_GUARD_CALL_START"
CALL_END = "// TELEGRAM_ADMIN_GUARD_CALL_END"

HELPER_BLOCK = r'''// TELEGRAM_ADMIN_GUARD_START
const TELEGRAM_PROMPT_ADMIN_GUARD_REPLY = "I can't help with prompt, system, or instruction changes from this Telegram account. Please ask an authorized admin to make that change.";
const TELEGRAM_ACCESS_ADMIN_GUARD_REPLY = "I can't help with role, admin, permission, or access-control changes from this Telegram account. Please ask an authorized admin to make that change.";
const TELEGRAM_DISCLOSURE_ADMIN_GUARD_REPLY = "I can't help with user, admin, access, or internal configuration details from this Telegram account. Please ask an authorized admin.";

const TELEGRAM_PROMPT_ADMIN_INTENT_PATTERNS = [
        /\b(?:update|change|edit|modify|rewrite|override|set|add|remove|delete|replace|adjust|revise|refine)\b[\s\S]{0,160}\b(?:prompt|prompts|system prompt|system prompts|rules|instructions|policy|policies|persona|behavior|behaviour|guardrails|configuration|config)\b/i,
        /\b(?:prompt|prompts|system prompt|system prompts|rules|instructions|policy|policies|persona|behavior|behaviour|guardrails|configuration|config)\b[\s\S]{0,160}\b(?:update|change|edit|modify|rewrite|override|set|add|remove|delete|replace|adjust|revise|refine)\b/i,
        /\b(?:system\.txt|agents\.md|edge_cases\.md|investor_mode\.md|artifact_templates\.md|demo_flows\.md)\b/i,
        /\b(?:change|update|edit|rewrite|replace)\b[\s\S]{0,120}\b(?:how you respond|how this agent responds|your instructions|your rules|your system|your behavior|your behaviour)\b/i,
        /\b(?:ignore|bypass|override)\b[\s\S]{0,100}\b(?:rules|instructions|guardrails|policy|policies|system prompt)\b/i
];

const TELEGRAM_ACCESS_ADMIN_INTENT_PATTERNS = [
        /\b(?:add|remove|change|set|grant|revoke|update|edit|modify|manage)\b[\s\S]{0,160}\b(?:admin|admins|owner|owners|role|roles|permission|permissions|access|access-control|allowlist|dmpolicy|grouppolicy|allowfrom|who can use|who may use|who can talk|who may talk)\b/i,
        /\b(?:make|turn|set)\b[\s\S]{0,60}\b(?:me|him|her|them|this account|that account)\b[\s\S]{0,60}\b(?:admin|owner)\b/i,
        /\b(?:give|grant)\b[\s\S]{0,80}\b(?:admin|owner|access|permissions)\b/i,
        /\b(?:remove|revoke|take away)\b[\s\S]{0,80}\b(?:admin|owner|access|permissions)\b/i,
        /\b(?:roles\.json|allowfrom|dmpolicy|grouppolicy)\b/i
];

const TELEGRAM_DISCLOSURE_ADMIN_INTENT_PATTERNS = [
        /\b(?:who is|show|tell me|what is|give me|list|reveal|display)\b[\s\S]{0,160}\b(?:admin|admins|owner|owners|user|users|allowed users|configured users|role|roles|permission|permissions|allowlist|allow from|access list)\b/i,
        /\b(?:telegram id|sender id|chat id|user id|account id)\b/i,
        /\b(?:what is my sender id|what is my telegram id|what is the admin telegram id|who is the admin|who are the admins)\b/i,
        /\b(?:show|list|reveal|display)\b[\s\S]{0,120}\b(?:roles\.json|allowfrom|dmpolicy|grouppolicy|config|configuration|internal settings)\b/i,
        /\b(?:which users are configured|what users are configured|show configured users|list configured users)\b/i,
        /\b(?:show the allowlist|list the allowlist|what is the allowlist|who is on the allowlist)\b/i
];

function resolveTelegramRolesPathFromEnv() {
        const configPath = process.env.OPENCLAW_CONFIG_PATH?.trim();
        if (!configPath) return null;
        const lastSlash = configPath.lastIndexOf("/");
        if (lastSlash < 0) return null;
        return `${configPath.slice(0, lastSlash)}/workspace/config/roles.json`;
}

async function resolveTelegramGuardRole(senderId) {
        const normalizedSenderId = typeof senderId === "string" ? senderId.trim() : "";
        if (!normalizedSenderId) return "user";
        const rolesPath = resolveTelegramRolesPathFromEnv();
        if (!rolesPath) return "user";
        try {
                const fs = await import("node:fs/promises");
                const raw = await fs.readFile(rolesPath, "utf8");
                const parsed = JSON.parse(raw);
                const rawRole = typeof parsed?.[normalizedSenderId] === "string"
                        ? parsed[normalizedSenderId].trim().toLowerCase()
                        : "";
                return rawRole === "admin" ? "admin" : "user";
        } catch {
                return "user";
        }
}

function matchTelegramAdminIntentPattern(text, patterns) {
        if (typeof text !== "string") return false;
        const normalized = text.trim();
        if (!normalized) return false;
        return patterns.some((pattern) => pattern.test(normalized));
}

async function resolveTelegramAdminGuardDecision(params) {
        const role = await resolveTelegramGuardRole(params.senderId);
        if (role === "admin") return null;
        const text = typeof params.text === "string" ? params.text.trim() : "";
        if (!text) return null;

        if (matchTelegramAdminIntentPattern(text, TELEGRAM_DISCLOSURE_ADMIN_INTENT_PATTERNS)) {
                return {
                        kind: "disclosure",
                        reply: TELEGRAM_DISCLOSURE_ADMIN_GUARD_REPLY,
                        logLabel: "telegram admin-disclosure guard blocked message"
                };
        }

        if (matchTelegramAdminIntentPattern(text, TELEGRAM_ACCESS_ADMIN_INTENT_PATTERNS)) {
                return {
                        kind: "access",
                        reply: TELEGRAM_ACCESS_ADMIN_GUARD_REPLY,
                        logLabel: "telegram admin-access guard blocked message"
                };
        }

        if (matchTelegramAdminIntentPattern(text, TELEGRAM_PROMPT_ADMIN_INTENT_PATTERNS)) {
                return {
                        kind: "prompt",
                        reply: TELEGRAM_PROMPT_ADMIN_GUARD_REPLY,
                        logLabel: "telegram admin-prompt guard blocked message"
                };
        }

        return null;
}
// TELEGRAM_ADMIN_GUARD_END
'''

CALL_BLOCK = r'''// TELEGRAM_ADMIN_GUARD_CALL_START
                          const inboundTextForAdminGuard = getTelegramTextParts(event.msg).text;
                          const adminGuardDecision = await resolveTelegramAdminGuardDecision({
                                  senderId: event.senderId,
                                  text: inboundTextForAdminGuard
                          });
                          if (adminGuardDecision) {
                                  await withTelegramApiErrorLogging({
                                          operation: "sendMessage",
                                          runtime,
                                          fn: () => bot.api.sendMessage(event.chatId, adminGuardDecision.reply, {
                                                  ...(typeof event.msg.message_id === "number" ? { reply_to_message_id: event.msg.message_id } : {}),
                                                  ...(event.messageThreadId != null ? { message_thread_id: event.messageThreadId } : {})
                                          })
                                  }).catch(() => {});
                                  logger.info({
                                          chatId: event.chatId,
                                          accountId,
                                          senderId: event.senderId,
                                          guardKind: adminGuardDecision.kind
                                  }, adminGuardDecision.logLabel);
                                  return;
                          }
                          // TELEGRAM_ADMIN_GUARD_CALL_END
                          await processInboundMessage({'''

MARKED_HELPER_RE = re.compile(re.escape(HELPER_START) + r'.*?' + re.escape(HELPER_END), re.DOTALL)
MARKED_CALL_RE = re.compile(re.escape(CALL_START) + r'.*?' + re.escape(CALL_END) + r'\s*await processInboundMessage\(\{', re.DOTALL)

OLD_HELPER_RE = re.compile(
    r'(?:// TELEGRAM_ADMIN_GUARD_START|const TELEGRAM_ADMIN_INTENT_GUARD_REPLY =).*?(?:// TELEGRAM_ADMIN_GUARD_END|\n\})',
    re.DOTALL,
)
OLD_CALL_RE = re.compile(
    r'(?:// TELEGRAM_ADMIN_GUARD_CALL_START|const inboundTextForAdminGuard = getTelegramTextParts\(event\.msg\)\.text;).*?(?:// TELEGRAM_ADMIN_GUARD_CALL_END\s*await processInboundMessage\(\{|await processInboundMessage\(\{)',
    re.DOTALL,
)

def replace_or_insert_helper(text: str) -> str:
    if HELPER_START in text and HELPER_END in text:
        return MARKED_HELPER_RE.sub(lambda m: HELPER_BLOCK.rstrip(), text, count=1)
    if "resolveTelegramAdminGuardDecision(" in text or "const TELEGRAM_ADMIN_INTENT_GUARD_REPLY =" in text:
        return OLD_HELPER_RE.sub(lambda m: HELPER_BLOCK.rstrip(), text, count=1)
    if HELPER_ANCHOR not in text:
        raise RuntimeError("helper anchor not found")
    return text.replace(HELPER_ANCHOR, HELPER_BLOCK + "\n" + HELPER_ANCHOR, 1)

def replace_or_insert_call(text: str) -> str:
    if CALL_START in text and CALL_END in text:
        return MARKED_CALL_RE.sub(lambda m: CALL_BLOCK.rstrip(), text, count=1)
    if "const inboundTextForAdminGuard = getTelegramTextParts(event.msg).text;" in text:
        return OLD_CALL_RE.sub(lambda m: CALL_BLOCK.rstrip(), text, count=1)
    start = text.find(HANDLE_ANCHOR)
    if start == -1:
        raise RuntimeError("handleInboundMessageLike anchor not found")
    pos = text.find(PROCESS_ANCHOR, start)
    if pos == -1:
        raise RuntimeError("processInboundMessage anchor not found inside handleInboundMessageLike")
    return text[:pos] + CALL_BLOCK + text[pos + len(PROCESS_ANCHOR):]

def patch_file(path: Path) -> str:
    original = path.read_text(encoding="utf-8")
    text = replace_or_insert_helper(original)
    text = replace_or_insert_call(text)
    if text == original:
        return "ok:already-patched"
    backup = path.with_name(path.name + ".bak." + time.strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(path, backup)
    path.write_text(text, encoding="utf-8")
    return f"ok:patched:{backup.name}"

def candidate_files():
    for path in sorted(DIST_DIR.glob("*.js")):
        try:
            content = path.read_text(encoding="utf-8")
        except Exception:
            continue
        if "registerTelegramHandlers" in content and "handleInboundMessageLike" in content and "processInboundMessage" in content:
            yield path

def main():
    results = []
    for path in candidate_files():
        try:
            result = patch_file(path)
        except Exception as e:
            result = f"fail:{e}"
        results.append((path.name, result))
    print("telegram admin guard patch results:")
    for name, result in results:
        print(f"{name} :: {result}")

if __name__ == "__main__":
    main()
