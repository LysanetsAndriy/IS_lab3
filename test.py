import random

# --- 1. Визначення "Проблеми" та "Генів" ---

# Наша ціль, яку ГА має "вгадати"
TARGET_STRING = "HELLO WORLD"
# Набір "генів" (можливі символи, які може використовувати ГА)
VALID_GENES = " ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# Довжина нашої "хромосоми"
GENOME_LENGTH = len(TARGET_STRING)

# --- 2. Параметри Генетичного Алгоритму ---
POPULATION_SIZE = 100  # Кількість "особин" (рішень) у кожному поколінні
MUTATION_RATE = 0.01  # 1% шанс мутації для кожного "гена" (символу)
GENERATIONS = 1000  # Максимальна кількість поколінь для еволюції


# === Функції Генетичного Алгоритму ===

def create_individual() -> list:
    """
    Створює одну "особину" (хромосому).
    Це просто випадковий набір символів довжиною GENOME_LENGTH.
    Ми використовуємо список (list) символів, бо з ним легше працювати
    (наприклад, для мутації), ніж з незмінними рядками (string).
    """
    return [random.choice(VALID_GENES) for _ in range(GENOME_LENGTH)]


def calculate_fitness(individual: list) -> int:
    """
    Розраховує "Придатність" (Fitness) особини.
    Fitness - це те, наскільки "хороше" наше рішення.
    У нашому випадку - це просто кількість символів,
    що збігаються з TARGET_STRING на тій самій позиції.
    """
    fitness = 0
    for i in range(GENOME_LENGTH):
        if individual[i] == TARGET_STRING[i]:
            fitness += 1
    return fitness


def tournament_selection(population: list) -> list:
    """
    Проводить "Турнірний Відбір" (Selection).
    Це один зі способів обрати "батьків" для розмноження,
    віддаючи перевагу тим, у кого вищий Fitness.
    """
    # Розмір турніру
    tournament_size = 3
    # Обираємо 3 випадкових "учасників" з усієї популяції
    tournament_contenders = random.sample(population, tournament_size)

    # Визначаємо переможця (того, у кого найвищий Fitness)
    winner = max(tournament_contenders, key=calculate_fitness)
    return winner


def crossover(parent1: list, parent2: list) -> list:
    """
    Проводить "Схрещування" (Crossover) двох батьків.
    Ми використовуємо "одноточкове схрещування".
    """
    # Обираємо випадкову "точку розрізу"
    crossover_point = random.randint(1, GENOME_LENGTH - 1)

    # Створюємо "дитину", комбінуючи частини батьків
    # (частина 1 від parent1) + (частина 2 від parent2)
    child = parent1[:crossover_point] + parent2[crossover_point:]
    return child


def mutate(individual: list) -> list:
    """
    Проводить "Мутацію" (Mutation) особини.
    З невеликою ймовірністю (MUTATION_RATE) кожен "ген" (символ)
    може бути замінений на новий випадковий "ген".
    """
    mutated_individual = individual[:]  # Копіюємо, щоб не змінити оригінал
    for i in range(GENOME_LENGTH):
        if random.random() < MUTATION_RATE:
            # Ген мутує! Замінюємо його на новий випадковий
            mutated_individual[i] = random.choice(VALID_GENES)
    return mutated_individual


# === Головний цикл Генетичного Алгоритму ===

def main():
    print(f"Ціль: '{TARGET_STRING}'")
    print(f"Розмір популяції: {POPULATION_SIZE}, Шанс мутації: {MUTATION_RATE * 100}%\n")

    # [СТАРТ] 1. Ініціалізація Популяції
    # Створюємо нашу початкову популяцію зі 100 випадкових особин
    population = [create_individual() for _ in range(POPULATION_SIZE)]

    # Запускаємо цикл "Поколінь"
    for generation in range(GENERATIONS):

        # [КРОК 2] Оцінка (Evaluation)
        # Рахуємо придатність для всіх і сортуємо популяцію,
        # щоб найкраща особина була на першому місці.
        ranked_population = sorted(population, key=calculate_fitness, reverse=True)

        # Знаходимо найкращу особину поточного покоління
        best_individual = ranked_population[0]
        best_fitness = calculate_fitness(best_individual)

        # "best_individual" - це список, перетворимо його на рядок для друку
        best_string = "".join(best_individual)

        print(
            f"Покоління {generation:3}: Найкращий Fitness: {best_fitness:2}/{GENOME_LENGTH} | Результат: '{best_string}'")

        # [КРОК 3] Перевірка на завершення
        # Якщо ми "вгадали" рядок, завершуємо еволюцію
        if best_fitness == GENOME_LENGTH:
            print(f"\nРішення знайдено за {generation} поколінь!")
            break

        # [КРОК 4-6] Створення нової популяції
        new_population = []

        # "Елітизм": ми гарантовано додаємо 1 найкращу особину
        # в наступне покоління. Це гарантує, що ми не "втратимо"
        # найкраще знайдене рішення.
        new_population.append(best_individual)

        # Заповнюємо решту популяції "дітьми"
        while len(new_population) < POPULATION_SIZE:
            # [КРОК 4] Відбір (Selection)
            parent1 = tournament_selection(population)
            parent2 = tournament_selection(population)

            # [КРОК 5] Схрещування (Crossover)
            child = crossover(parent1, parent2)

            # [КРОК 6] Мутація (Mutation)
            mutated_child = mutate(child)

            # Додаємо нову "дитину" до наступного покоління
            new_population.append(mutated_child)

        # [КРОК 7] Заміна
        # Замінюємо стару популяцію новою
        population = new_population

    if best_fitness != GENOME_LENGTH:
        print(f"\nРішення не знайдено за {GENERATIONS} поколінь. Найкращий результат:")
        print(f"'{''.join(best_individual)}' з Fitness {best_fitness}")


if __name__ == "__main__":
    main()
