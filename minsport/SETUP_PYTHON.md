# Быстрая инструкция для установки Python

## Windows Store Python (текущее состояние)

Python в Windows Store требует дополнительной установки. Вот два варианта:

### Вариант 1: Установить через Windows Store (простой)

1. Откройте PowerShell и выполните:
   ```powershell
   python
   ```
   Система предложит установить Python из Microsoft Store. Согласитесь.

2. После установки вернитесь в `minsport` и запустите:
   ```powershell
   pip install -r requirements.txt
   python main_agent.py --test-mode
   ```

### Вариант 2: Установить с python.org (рекомендуется)

1. Загрузите [Python 3.11+](https://www.python.org/downloads/windows/)
2. При установке **отметьте**:
   - ✓ "Add Python to PATH"
   - ✓ "Install for all users" (если у вас права администратора)
3. Перезагрузите PowerShell
4. Вернитесь в `minsport`:
   ```powershell
   pip install -r requirements.txt
   python main_agent.py --test-mode
   ```

## Проверка

После установки:
```powershell
python --version     # Должна быть 3.8+
pip --version        # Должна работать
python test_imports.py  # Проверьте модули
```

**Статус сейчас**: Все модули Python готовы в коде, ждём рабочего интерпретатора.
