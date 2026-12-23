import type { FormEvent } from 'react'
import type { Role, User } from '../types'
import LocationFields from './LocationFields'

interface Props {
  users: User[]
  me: User
  onRole: (user: User, role: Role) => void
  onShelter: (event: FormEvent<HTMLFormElement>) => void
}

export default function AdminPanel({ users, me, onRole, onShelter }: Props) {
  return (
    <>
      <section>
        <h2>Add a shelter</h2>
        <form onSubmit={onShelter}>
          <label>Name<input name="shelter_name" maxLength={150} required /></label>
          <label>Address<input name="address" maxLength={500} required /></label>
          <div className="pair">
            <label>Capacity<input name="capacity" type="number" min={1} required /></label>
            <label>Free places<input name="available_capacity" type="number" min={0} required /></label>
          </div>
          <LocationFields />
          <button>Add shelter</button>
        </form>
      </section>
      <section>
        <h2>Users</h2>
        <ul>
          {users.map((user) => (
            <li key={user.id} className="row">
              <span>{user.full_name}<br /><small>{user.email}</small></span>
              <select
                aria-label={`Role for ${user.full_name}`}
                value={user.role}
                disabled={user.id === me.id}
                onChange={(e) => onRole(user, e.target.value as Role)}
              >
                <option value="citizen">Citizen</option>
                <option value="officer">Officer</option>
                <option value="admin">Admin</option>
              </select>
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}
