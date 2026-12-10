import type { FileToImport } from '../api/imports'

/** Fichiers choisis par un champ <input type="file">, avec dossier si l'utilisateur en a choisi un. */
export function fromFileList(list: FileList | File[]): FileToImport[] {
  return Array.from(list).map((file) => ({
    file,
    relativePath: (file as File & { webkitRelativePath?: string }).webkitRelativePath ?? '',
  }))
}

type Entry = FileSystemEntry
const isFile = (entry: Entry): entry is FileSystemFileEntry => entry.isFile
const isDirectory = (entry: Entry): entry is FileSystemDirectoryEntry => entry.isDirectory

function readFile(entry: FileSystemFileEntry): Promise<File> {
  return new Promise((resolve, reject) => entry.file(resolve, reject))
}

async function readAllEntries(dir: FileSystemDirectoryEntry): Promise<Entry[]> {
  const reader = dir.createReader()
  const all: Entry[] = []
  // readEntries renvoie les entrées par paquets : on lit jusqu'à un paquet vide.
  for (;;) {
    const batch = await new Promise<Entry[]>((resolve, reject) => reader.readEntries(resolve, reject))
    if (!batch.length) return all
    all.push(...batch)
  }
}

async function walk(entry: Entry, out: FileToImport[]): Promise<void> {
  if (isFile(entry)) {
    const file = await readFile(entry)
    const path = entry.fullPath.replace(/^\//, '')
    out.push({ file, relativePath: path.includes('/') ? path : '' })
  } else if (isDirectory(entry)) {
    for (const child of await readAllEntries(entry)) await walk(child, out)
  }
}

/** Fichiers et dossiers déposés par glisser-déposer, dossiers parcourus récursivement. */
export async function fromDataTransfer(data: DataTransfer): Promise<FileToImport[]> {
  const entries = Array.from(data.items)
    .map((item) => (item.kind === 'file' ? item.webkitGetAsEntry?.() : null))
    .filter((entry): entry is Entry => Boolean(entry))
  if (!entries.length) return fromFileList(data.files)
  const out: FileToImport[] = []
  for (const entry of entries) await walk(entry, out)
  return out
}
