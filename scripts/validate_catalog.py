from catalog_lib import read_entries

if __name__ == '__main__':
    entries = read_entries()
    print(f'{len(entries)} entrées valides (solutions, formats historiques et plugins).')
