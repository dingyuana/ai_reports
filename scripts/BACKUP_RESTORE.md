# 运行时备份与恢复

## 备份

```bash
cd /data/disk/ai_reports
./scripts/backup_runtime.sh
```

默认写入 `/data/disk/ai_reports_backups`，保留 7 天。备份内容包括：

- `data/users.db`（使用 SQLite backup API，保证一致性）
- `.env`（权限 600）
- `student_reports/`、`graded_reports/`、`output/`、`reports/`
- `criteria.json`、`config.json`（存在时）

可选加密：

```bash
BACKUP_PASSPHRASE_FILE=/root/.backup-passphrase ./scripts/backup_runtime.sh
```

## 恢复

1. 停止服务：`systemctl stop ai-reports`
2. 解压备份到临时目录：
   ```bash
   mkdir -p /tmp/ai_reports_restore
   tar -xzf /data/disk/ai_reports_backups/ai_reports_runtime_YYYYmmdd_HHMMSS.tar.gz -C /tmp/ai_reports_restore
   ```
   加密备份先执行：
   ```bash
   gpg --decrypt --output /tmp/ai_reports_restore.tar.gz /path/to/backup.tar.gz.gpg
   ```
3. 恢复数据库、`.env` 和报告目录到 `/data/disk/ai_reports`，保持 `.env` 权限 600。
4. 修正属主：`chown -R ai-reports:ai-reports /data/disk/ai_reports`
5. 启动服务：`systemctl start ai-reports`
6. 验证：`curl -fsS http://127.0.0.1:18080/health` 和 `curl -fsS http://127.0.0.1:18080/api/health/ready`

`.env` 包含密钥，备份文件和恢复目录都应限制访问权限，不要提交到 git。
