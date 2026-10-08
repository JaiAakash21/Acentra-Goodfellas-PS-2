<<<<<<< HEAD
import { redirect } from 'next/navigation';

export default function Home() {
  redirect('/patient');
=======
import PatientDashboard from './patient/page';

export default function Home() {
  return <PatientDashboard />;
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
}
