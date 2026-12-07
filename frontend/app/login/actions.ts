'use server';

import { cookies } from 'next/headers';
import { redirect } from 'next/navigation';

export async function loginAction(formData: FormData) {
  const password = formData.get('password');
  const validPassword = process.env.APP_PASSWORD;

  if (!validPassword) {
    return { error: 'Configuración incompleta: APP_PASSWORD no definida' };
  }

  if (password === validPassword) {
    const cookieStore = await cookies();
    cookieStore.set('vam_auth_token', 'authenticated_user', {
      httpOnly: true,
      secure: process.env.NODE_ENV === 'production',
      sameSite: 'lax',
      path: '/',
      maxAge: 60 * 60 * 24 * 7,
    });

    redirect('/');
  }

  return { error: 'Contraseña incorrecta' };
}
