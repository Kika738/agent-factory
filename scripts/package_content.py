from catalog_lib import ROOT, arguments, package, selected_entries

if __name__ == '__main__':
    arguments('Préparer les archives des contenus sélectionnés')
    for entry in selected_entries():
        print(package(entry, ROOT / 'build' / 'downloads'))
